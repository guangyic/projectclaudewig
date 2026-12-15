"""Automatic harmonic analysis, so that every one of the 32 sonatas can be learned from.

The DCML annotations cover 64 of the 102 sonata movements. A stack of dilated convolutions reads the music an
eighth note at a time and predicts what an annotator would write there: local key, chord root, type
and bass, and whether a cadence falls on it. It learns from all 740 annotated scores, with every
piece transposed at random, and is checked on the held-out Beethoven movements. The predictions
are then turned back into chords and phrases for the 38 movements nobody has annotated.

  python -m claudewig.labeller train      # ~10 min on an M4 Pro
  python -m claudewig.labeller label      # writes data/cache/beethoven_auto.pkl
"""
from __future__ import annotations
import bisect
import json
import pickle
import sys
import time
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from . import theory as T
from .corpus import CACHE, RAW, ROOT, TPQ, Chord, Phrase, Score, _rows, load_all, read_bars, read_notes
from .tokens import CADS, CTYPES

STEP = TPQ // 2                      # one frame per eighth note
NF = 12 * 4 + 25
HEADS = dict(key=24, root=12, ctype=len(CTYPES), bass=12, cad=len(CADS))


def features(s: Score) -> np.ndarray:
    """Per frame: sounding pitch classes (duration-weighted), struck pitch classes, lowest sounding and
    lowest struck pitch class, and the frame's place in the bar."""
    end = max(max(n.on + n.dur for n in s.notes), s.bars[-1].on + s.bars[-1].length)
    F_ = end // STEP + 1
    x = np.zeros((F_, NF), np.float32)
    low = np.full(F_, 999)
    lowon = np.full(F_, 999)
    for n in s.notes:
        a, z = n.on // STEP, max(n.on // STEP + 1, (n.on + n.dur) // STEP)
        x[a:z, n.pitch % 12] += 1
        x[a, 12 + n.pitch % 12] += 1
        low[a:z] = np.minimum(low[a:z], n.pitch)
        lowon[a] = min(lowon[a], n.pitch)
    x[:, :24] = np.log1p(x[:, :24])
    for f in range(F_):
        if low[f] < 999:
            x[f, 24 + low[f] % 12] = 1
        if lowon[f] < 999:
            x[f, 36 + lowon[f] % 12] = 1
    st = [b.on for b in s.bars]
    for f in range(F_):
        b = s.bars[max(0, bisect.bisect_right(st, f * STEP) - 1)]
        k = (f * STEP - b.on) // STEP
        x[f, 48 + min(k, 23)] = 1
        x[f, 72] = k == 0
    return x


def targets(s: Score, F_) -> np.ndarray:
    y = np.full((F_, 5), -1, np.int64)
    cs = s.chords
    on = [c.on for c in cs]
    for f in range(F_):
        i = bisect.bisect_right(on, f * STEP) - 1
        if i < 0:
            continue
        c = cs[i]
        y[f, :4] = [c.tonic + 12 * c.mode, c.root, CTYPES.index(c.ctype), c.bass]
        y[f, 4] = 0
    for p in s.phrases:
        f = p.end // STEP
        if p.cadence in CADS and 0 <= f < F_:
            y[f, 4] = CADS.index(p.cadence)
    return y


def shift(x, y, k):
    x = x.copy()
    for a in (0, 12, 24, 36):
        x[:, a:a + 12] = np.roll(x[:, a:a + 12], k, 1)
    y = y.copy()
    ok = y[:, 0] >= 0
    y[ok, 0] = (y[ok, 0] % 12 + k) % 12 + 12 * (y[ok, 0] // 12)
    for j in (1, 3):
        y[ok, j] = (y[ok, j] + k) % 12
    return x, y


class Net(nn.Module):
    """Dilated convolutions looking both ways: each frame sees about 30 bars either side."""

    def __init__(self, h=256, dil=(1, 2, 4, 8, 16, 32, 64, 1, 2, 4, 8, 16)):
        super().__init__()
        self.inp = nn.Linear(NF, h)
        self.convs = nn.ModuleList(nn.Conv1d(h, h, 3, padding=d, dilation=d) for d in dil)
        self.norms = nn.ModuleList(nn.GroupNorm(1, h) for _ in dil)
        self.drop = nn.Dropout(0.15)
        self.heads = nn.ModuleDict({k: nn.Linear(h, n) for k, n in HEADS.items()})

    def forward(self, x):
        h = self.inp(x).transpose(1, 2)
        for c, n in zip(self.convs, self.norms):
            h = h + self.drop(F.gelu(c(n(h))))
        h = h.transpose(1, 2)
        return {k: m(h) for k, m in self.heads.items()}


def dataset():
    from .train_notes import HELD_OUT
    tr, va = [], []
    for s in load_all():
        x = features(s)
        y = targets(s, len(x))
        (va if s.corpus == "beethoven_piano_sonatas" and s.name in HELD_OUT else tr).append((x, y, s.corpus.startswith("beethoven")))
    return tr, va


def evaluate(net, va, dev):
    net.eval()
    hit = {k: [0, 0] for k in ("key", "root", "ctype", "bass", "chord")}
    tp = fp = fn = 0
    with torch.no_grad():
        for x, y, _ in va:
            o = net(torch.tensor(x)[None].to(dev))
            pr = {k: v[0].argmax(-1).cpu().numpy() for k, v in o.items()}
            ok = y[:, 0] >= 0
            for j, k in enumerate(("key", "root", "ctype", "bass")):
                hit[k][0] += (pr[k][ok] == y[ok, j]).sum()
                hit[k][1] += ok.sum()
            full = (pr["root"] == y[:, 1]) & (pr["ctype"] == y[:, 2]) & (pr["bass"] == y[:, 3])
            hit["chord"][0] += full[ok].sum()
            hit["chord"][1] += ok.sum()
            pc = pr["cad"] > 0
            tc = y[:, 4] > 0
            near = lambda a, b: np.array([b[max(0, i - 4):i + 5].any() for i in np.where(a)[0]])
            if pc.any():
                m = near(pc, tc)
                tp += m.sum()
                fp += (~m).sum()
            if tc.any():
                fn += (~near(tc, pc)).sum()
    net.train()
    r = {k: round(float(a / max(1, b)), 3) for k, (a, b) in hit.items()}
    r["cadence precision"] = round(tp / max(1, tp + fp), 3)
    r["cadence recall"] = round((tp + 0.0) / max(1, tp + fn), 3)
    return r


def train(steps=6000):
    from .model import device
    dev = device()
    tr, va = dataset()
    print(len(tr), "train", len(va), "held-out Beethoven", flush=True)
    w = np.array([len(x) * (3 if b else 1) for x, _, b in tr], float)
    w /= w.sum()
    net = Net().to(dev)
    opt = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=0.01)
    rng = np.random.default_rng(0)
    cw = torch.ones(len(CADS)).to(dev)
    cw[1:] = 8.0
    best, log, t0 = -1, [], time.time()
    L = 384
    for step in range(steps):
        for g in opt.param_groups:
            g["lr"] = 2e-3 * min(1, (step + 1) / 300) * 0.5 * (1 + np.cos(np.pi * step / steps)) + 1e-5
        xs, ys = [], []
        for i in rng.choice(len(tr), 24, p=w):
            x, y, _ = tr[i]
            a = rng.integers(0, max(1, len(x) - L))
            x, y = shift(x[a:a + L], y[a:a + L], int(rng.integers(12)))
            xs.append(np.pad(x, ((0, L - len(x)), (0, 0))))
            ys.append(np.pad(y, ((0, L - len(y)), (0, 0)), constant_values=-1))
        x, y = torch.tensor(np.stack(xs)).to(dev), torch.tensor(np.stack(ys)).to(dev)
        o = net(x)
        loss = sum(F.cross_entropy(o[k].flatten(0, 1), y[..., j].flatten(), ignore_index=-1,
                                   weight=cw if k == "cad" else None) for j, k in enumerate(HEADS))
        opt.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 1.0)
        opt.step()
        if step % 500 == 499:
            r = evaluate(net, va, dev)
            r["step"], r["loss"] = step + 1, round(loss.item(), 3)
            log.append(r)
            print(r, f"{time.time()-t0:.0f}s", flush=True)
            if r["chord"] > best:
                best = r["chord"]
                torch.save(net.state_dict(), ROOT / "runs/labeller.pt")
    b = max(log, key=lambda r: r["chord"])
    (ROOT / "results/labeller.json").write_text(json.dumps(dict(best=b, history=log), indent=1))


# ---------------------------------------------------------------- labelling
UNANNOTATED = ["04-1", "04-2", "04-3", "04-4", "11-1", "11-2", "11-3", "11-4", "12-1", "12-2", "12-3", "12-4",
               "13-1", "13-2", "13-3", "13-4", "14-1", "14-2", "14-3", "15-1", "15-2", "15-3", "15-4",
               "29-1", "29-2", "29-3", "29-4"]
MISSING = ["22-1", "22-2", "25-1", "25-2", "25-3", "27-1", "27-2", "28-1", "28-2", "28-3", "28-4"]


def unlabelled():
    base = RAW / "beethoven_piano_sonatas"
    for nm in UNANNOTATED:
        bars = read_bars(_rows(base / "measures" / f"{nm}.measures.tsv"))
        notes = read_notes(_rows(base / "notes" / f"{nm}.notes.tsv"))
        yield Score(nm, "beethoven_auto", (0, 0), bars, notes, [], [])
    from .kern import load_kern
    for nm in MISSING:
        yield load_kern(nm)


def annotate(net, s: Score, dev="cpu") -> Score:
    x = features(s)
    with torch.no_grad():
        o = {k: F.softmax(v[0], -1).cpu().numpy() for k, v in net(torch.tensor(x)[None].to(dev)).items()}
    key, root, ty, bass = (o[k].argmax(-1) for k in ("key", "root", "ctype", "bass"))
    sound = x[:, :12].sum(1) > 0
    chords, last = [], None
    for f in range(len(x)):
        lab = (int(key[f]), int(root[f]), int(ty[f]), int(bass[f]))
        if lab != last and (sound[f] or last is None):
            chords.append(Chord(f * STEP, lab[0] % 12, lab[0] // 12, lab[1], CTYPES[lab[2]], lab[3]))
            last = lab
    # a label lasting a single eighth off the beat is usually a passing note, not a chord
    chords = [c for i, c in enumerate(chords) if i + 1 == len(chords) or chords[i + 1].on - c.on >= STEP * 2 or c.on % TPQ == 0]
    cad = o["cad"][:, 1:].max(1)
    cad_t = o["cad"][:, 1:].argmax(1) + 1
    peaks = [f for f in range(len(x)) if cad[f] > 0.5 and cad[f] == cad[max(0, f - 8):f + 9].max()]
    phrases, start = [], 0
    for f in peaks:
        if f * STEP - start >= 2 * TPQ * 2:
            phrases.append(Phrase(start, f * STEP, CADS[int(cad_t[f])]))
            start = f * STEP + STEP
    end = s.bars[-1].on + s.bars[-1].length
    if end - start > 4 * TPQ:
        phrases.append(Phrase(start, end, ""))
    home_key = int(np.bincount(key[sound], minlength=24).argmax()) if sound.any() else 0
    first = chords[0] if chords else None
    home = (first.tonic, first.mode) if first else (home_key % 12, home_key // 12)
    return Score(s.name, s.corpus, home, s.bars, s.notes, chords, phrases)


def label():
    net = Net()
    net.load_state_dict(torch.load(ROOT / "runs/labeller.pt", map_location="cpu"))
    net.eval()
    out = []
    for s in unlabelled():
        a = annotate(net, s)
        out.append(a)
        print(a.name, len(a.bars), "bars", len(a.notes), "notes", len(a.chords), "chords", len(a.phrases), "phrases,",
              "home", T.key_name(*a.home), flush=True)
    (CACHE / "beethoven_auto.pkl").write_bytes(pickle.dumps(out))


if __name__ == "__main__":
    {"train": train, "label": label}[sys.argv[1]]()
