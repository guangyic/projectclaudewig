"""Performance model: turns a flat score into timing, dynamics, articulation and pedalling.

A bidirectional GRU learns from aligned recordings. Each training performance has its own
style vector, so the network learns individual interpretations instead of averaging
many pianists into a bland one; generation picks one pianist's vector.
"""
from __future__ import annotations
import json
import math
import pickle
import sys
import numpy as np
from .corpus import CACHE, ROOT
from .npmodel import ASSETS, NPPerfNet
from .perform_data import FEATS, TARGETS
try:                                   # needed for training only; composing runs on numpy
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
except ImportError:
    torch = None

SEG = 256
CI = [FEATS.index(k) for k in ("phrase_known", "phrase_from", "phrase_to", "phrase_pos", "cad_strong", "chord_change", "nonchord")]


class PerfNet(nn.Module if torch else object):
    def __init__(self, n_style, d=160, z=16):
        super().__init__()
        self.style = nn.Embedding(n_style, z)
        nn.init.normal_(self.style.weight, std=0.1)
        self.inp = nn.Sequential(nn.Linear(len(FEATS) + z, d), nn.GELU(), nn.Dropout(0.1))
        self.rnn = nn.GRU(d, d, 2, batch_first=True, bidirectional=True, dropout=0.15)
        self.out = nn.Sequential(nn.Linear(2 * d + z, d), nn.GELU(), nn.Linear(d, len(TARGETS)))

    def forward(self, x, z):
        z = z[:, None].expand(-1, x.shape[1], -1)
        h, _ = self.rnn(self.inp(torch.cat((x, z), -1)))
        return self.out(torch.cat((h, z), -1))


def losses(p, y, ok, ped):
    m = ok.float()
    reg = F.smooth_l1_loss(p[..., :4], y[..., :4], reduction="none", beta=0.5)
    per = [(reg[..., i] * m).sum() / m.sum() for i in range(4)]
    b = F.binary_cross_entropy_with_logits(p[..., 4:], y[..., 4:], reduction="none").mean(-1)
    mp = m * ped[:, None]
    return per + [(b * mp).sum() / mp.sum().clamp(min=1)]


def train(steps=5000):
    D = pickle.loads((CACHE / "performances.pkl").read_bytes())
    D = [d for d in D if len(d["x"]) > SEG + 8]
    torch.manual_seed(0)
    rng = np.random.default_rng(0)
    w = np.array([len(d["x"]) * {"Beethoven": 3, "Mozart": 2, "Haydn": 2, "Schubert": 1.5}.get(d["composer"], .6) * (2 if d["joined"] else 1) for d in D], float)
    w /= w.sum()
    net = PerfNet(len(D))
    opt = torch.optim.AdamW([{"params": [p for n, p in net.named_parameters() if n != "style.weight"], "weight_decay": 0.01},
                             {"params": [net.style.weight], "weight_decay": 0.0}], lr=2e-3)
    # the last 12% of every performance is never trained on
    cut = [int(len(d["x"]) * 0.88) for d in D]
    vi = [i for i in range(len(D)) if D[i]["composer"] == "Beethoven" and len(D[i]["x"]) - cut[i] > SEG][:96]

    def seg(i, a):
        d = D[i]
        return d["x"][a:a + SEG], d["y"][a:a + SEG], d["ok"][a:a + SEG], d["pedal"], i

    def stack(b):
        x, y, ok, pd, i = zip(*b)
        return torch.tensor(np.stack(x)), torch.tensor(np.stack(y)), torch.tensor(np.stack(ok)), torch.tensor(pd).float(), torch.tensor(i)

    vb = stack([seg(i, cut[i]) for i in vi])
    base = None
    for st in range(steps):
        for g in opt.param_groups:
            g["lr"] = 2e-3 * min(1, (st + 1) / 100) * 0.5 * (1 + math.cos(math.pi * st / steps)) + 1e-5
        x, y, ok, pd, i = stack([seg(i, rng.integers(0, cut[i] - SEG + 1)) if cut[i] > SEG else seg(i, 0) for i in rng.choice(len(D), 24, p=w)])
        hide = torch.rand(len(x)) < 0.15                # also learn to cope without annotations
        x[:, :, CI] = x[:, :, CI] * (~hide)[:, None, None]
        l = losses(net(x, net.style(i)), y, ok, pd)
        loss = 1.5 * l[0] + l[1] + 0.7 * l[2] + 1.5 * l[3] + l[4] + 1e-3 * net.style(i).pow(2).mean()
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
        opt.step()
        if st % 250 == 249:
            net.eval()
            with torch.no_grad():
                x, y, ok, pd, i = vb
                p = net(x, net.style(i))
                v = [round(t.item(), 4) for t in losses(p, y, ok, pd)]
                if base is None:
                    base = [round(t.item(), 4) for t in losses(torch.cat((y[..., :4].mean((0, 1)).expand_as(y[..., :4]), torch.logit(y[..., 4:].mean((0, 1)).clamp(.01, .99)).expand_as(y[..., 4:])), -1), y, ok, pd)]
                cor = [round(float(np.corrcoef(p[..., k][ok].numpy(), y[..., k][ok].numpy())[0, 1]), 3) for k in range(4)]
            net.train()
            print(st + 1, "val vel/dev/art/tempo/pedal", v, "mean-baseline", base, "corr", cor, flush=True)
            meta = [(d["key"], d["composer"], d["med"], d["pedal"], float(d["y"][:, 0].mean()), float(d["y"][:, 0].std()), float(d["y"][:, 3].std())) for d in D]
            torch.save(dict(state=net.state_dict(), n=len(D), meta=meta), ROOT / "runs/perform.pt")
            (ROOT / "results/perform.json").write_text(json.dumps(dict(step=st + 1, targets=["velocity", "timing", "articulation", "tempo", "pedal"], val=v, baseline=base, correlation=dict(zip(TARGETS, cor)))))


class Performer:
    """Plays a generated Score in the manner of one of the recorded pianists."""

    def __init__(self, path=None):
        self.net = NPPerfNet(path or ASSETS / "perform.npz")
        self.meta = self.net.meta["meta"]

    def pianists(self):
        """Interpretations the model reproduces best on passages it never trained on (see `calibrate`)."""
        f = ASSETS / "pianists.json"
        return json.loads(f.read_text())["styles"] if f.exists() else calibrate(self)

    def play(self, s, bpm, style=None, phrases=None, seed=0, rubato=1.35, dynamics=1.3):
        """Return (notes [(on, off, pitch, vel)], pedal [(t, value)], beat times) in seconds.

        Predictions vary less than real playing does (velocity spread 0.60 against 0.82 in recordings),
        so `dynamics` and `rubato` scale the variation back up. bpm counts quarter notes. `phrases` holds (start tick, end tick, dyn start, dyn end) shaping long-range dynamics.
        """
        from .corpus import TPQ
        from .perform_data import nonchord, phrase_rows, score_features
        rng = np.random.default_rng(seed)
        ns = sorted(s.notes, key=lambda n: (n.on, n.pitch))
        on = np.array([n.on for n in ns])
        dur, pit = np.array([n.dur for n in ns]), np.array([n.pitch for n in ns])
        left = np.array([n.hand for n in ns])
        bs = np.array([b.on for b in s.bars])
        bar = s.bars[0]
        phase = on - bs[np.searchsorted(bs, on, "right") - 1]
        beat = 1.5 if bar.num % 3 == 0 and bar.num > 3 else 4 / bar.den
        ph, ch = phrase_rows(s, on)
        x = score_features(on / TPQ, dur / TPQ, pit, left, beat, phase / TPQ, bar.length / TPQ, ph, np.stack([ch, nonchord(s, on, pit)], 1))
        if style is None:
            style = int(rng.choice(self.pianists()))
        y = self.net(x.astype(np.float32), self.net.style(style))

        # tempo: average the prediction in each beat, smooth, and integrate to a time map
        bt = int(round(beat * TPQ))
        nb = (bs[-1] + bar.length) // bt + 1
        bi = on // bt
        lt = np.full(nb, np.nan)
        for b in np.unique(bi):
            lt[b] = y[bi == b, 3].mean()
        good = ~np.isnan(lt)
        lt = np.interp(np.arange(nb), np.where(good)[0], lt[good])
        lt = np.convolve(np.pad(lt, 1, "edge"), [0.25, 0.5, 0.25], "valid") / 4
        lt = np.clip((lt - np.median(lt)) * rubato, -0.45, 0.6)
        last = int(on.max() // bt)
        for k, w in ((3, .06), (2, .14), (1, .28), (0, .45)):    # the final cadence broadens
            if last - k >= 0:
                lt[last - k] += w
        spb = 60 / bpm * beat * 2 ** lt
        t_beat = np.concatenate([[0], np.cumsum(spb)]) + 0.6
        time = lambda tick: np.interp(tick / bt, np.arange(nb + 1), t_beat)
        start = time(on) + y[:, 1] * 0.05
        # notes struck together stay together apart from the spread the model asked for
        start += rng.normal(0, 0.004, len(on))
        sounding = np.maximum(0.06, (time(on + dur) - time(on)) * 2 ** np.clip(y[:, 2], -2.2, 0.35))
        off = start + sounding
        v = y[:, 0]
        vel = 64 + 20 * (v.mean() + (v - v.mean()) * dynamics) + rng.normal(0, 1.5, len(on))
        if phrases:
            for a, b, d0, d1 in phrases:
                m = (on >= a) & (on < b)
                vel[m] += np.interp(on[m], [a, b], [d0, d1])
        vel = np.clip(vel, 18, 120)
        for p in np.unique(pit):                                  # a key must rise before it is struck again
            w = np.where(pit == p)[0]
            for i, j in zip(w, w[1:]):
                off[i] = min(off[i], max(start[i] + 0.04, start[j] - 0.03))
        prob = 1 / (1 + np.exp(-y[:, 4:]))
        chord_on = {c.on for c in s.chords}
        ped, down, held = [(0.0, 0)], False, 0
        for o in np.unique(on):
            m = on == o
            t, d, l = float(start[m].min()), prob[m, 0].mean(), prob[m, 1].mean()
            want = d > (0.42 if down else 0.5)
            change = o in chord_on or l > 0.6 or t - held > 3.5
            if down and (change or not want):
                ped.append((t + 0.005, 0))
                down = False
            if want and not down:
                ped.append((t + 0.085, int(70 + 50 * d)))         # syncopated pedalling: catch the new harmony
                down, held = True, t
        end = float(off.max())
        ped.append((end + (1.2 if down else 0.1), 0))
        return list(zip(start.tolist(), off.tolist(), pit.tolist(), vel.round().astype(int).tolist())), sorted(ped), t_beat, style


def calibrate(perf, keep=30):
    """Needs the training data and PyTorch; run on the training machine (writes results/pianists.json)."""
    tp = Performer.__new__(Performer)
    ck = torch.load(ROOT / "runs/perform.pt", map_location="cpu", weights_only=True)
    tp.net = PerfNet(ck["n"])
    tp.net.load_state_dict(ck["state"])
    tp.net.eval()
    perf = tp
    D = pickle.loads((CACHE / "performances.pkl").read_bytes())
    D = [d for d in D if len(d["x"]) > SEG + 8]
    rows = []
    for i, d in enumerate(D):
        c = int(len(d["x"]) * 0.88)
        x, y, ok = d["x"][c:], d["y"][c:], d["ok"][c:]
        if d["composer"] != "Beethoven" or not d["pedal"] or ok.sum() < 200:
            continue
        with torch.no_grad():
            p = perf.net(torch.tensor(x)[None], perf.net.style(torch.tensor([i])))[0].numpy()
        r = [float(np.corrcoef(p[ok, k], y[ok, k])[0, 1]) for k in (0, 3)]
        if 0.3 < p[ok, 3].std() < 1.1:                        # skip movements that change tempo outright
            rows.append((sum(r), i, p[ok].std(0)[:4], y[ok].std(0)[:4]))
    rows.sort(key=lambda t: -t[0])
    out = dict(styles=[r[1] for r in rows[:keep]], candidates=len(rows),
               predicted_spread=np.median([r[2] for r in rows], 0).round(2).tolist(), real_spread=np.median([r[3] for r in rows], 0).round(2).tolist())
    (ROOT / "results/pianists.json").write_text(json.dumps(out))
    (ASSETS / "pianists.json").write_text(json.dumps(out))
    return out["styles"]


if __name__ == "__main__":
    train()
