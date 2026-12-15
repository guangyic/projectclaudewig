"""Harmony planner: composes chord phrases with a given length, cadence and destination key.

A small transformer learns phrases from every annotated corpus as
  STYLE MODE METER BARS CAD TO_key  then  (| P_beat [K_key] chord)...
where chords are relative to the local key. Sampled phrases are only accepted when they
satisfy the theory they were asked for (real cadence, right length, right key).
"""
from __future__ import annotations
import bisect
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
import math
import random
import sys
import numpy as np
from . import theory as T
from .analysis import phrase_chords, rel
from .corpus import ROOT, TPQ, load_all
from .npmodel import ASSETS, NPTransformer
from .tokens import CADS, METERS, style_of

HALF = TPQ // 2                     # harmonic grid: eighth notes
MAXBARS, MAXLEN = 16, 160


@dataclass
class PlanChord:
    bar: int
    pos: int                        # ticks into the bar
    key: tuple[int, int]            # (semitones above the phrase's starting tonic, mode)
    chord: tuple[int, str, int]     # (root, type, bass) relative to that key's tonic


def phrase_tokens(s, p, cs, bars):
    starts = [b.on for b in s.bars]
    k0 = (cs[0].tonic, cs[0].mode)
    kr = lambda c: ((c.tonic - k0[0]) % 12, c.mode)
    b0 = bisect.bisect_right(starts, p.end) - bars
    bar = s.bars[min(b0 + 1, len(s.bars) - 1)]
    m = f"{bar.num}/{bar.den}"
    e = kr(cs[-1])
    out = [f"STYLE_{style_of(s.corpus, s.name)}", f"MODE_{k0[1]}", f"METER_{m if m in METERS else 'other'}",
           f"BARS_{bars}", f"CAD_{p.cadence or 'none'}", f"TO_{e[0]}_{e[1]}"]
    cur, key, last = 0, (0, k0[1]), None
    for c in cs:
        b = max(b0, bisect.bisect_right(starts, c.on) - 1)
        pos = max(0, round((c.on - starts[b]) / HALF))
        if kr(c) == key and rel(c) == last:
            continue
        while cur < b - b0:
            out.append("|")
            cur += 1
        out.append(f"P_{min(pos, 23)}")
        if kr(c) != key:
            key = kr(c)
            out.append(f"K_{key[0]}_{key[1]}")
        last = rel(c)
        out.append("C_%d_%s_%d" % last)
    return out + ["EOS"]


def dataset():
    data = []
    for s in load_all():
        for p, cs, bars in phrase_chords(s):
            if 2 <= bars <= MAXBARS:
                t = phrase_tokens(s, p, cs, bars)
                if len(t) < MAXLEN:
                    data.append((f"{s.corpus}/{s.name}", style_of(s.corpus, s.name), t))
    return data


def bigram_nll(train, val, known):
    """Baseline: add-k smoothed chord bigram, scored on chord tokens only."""
    bi, uni = defaultdict(Counter), Counter()
    ch = lambda t: ["<s>"] + [x for x in t if x.startswith("C_") and x in known]
    for _, _, t in train:
        c = ch(t)
        uni.update(c[1:])
        for a, b in zip(c, c[1:]):
            bi[a][b] += 1
    n, tot, V = 0, 0.0, len(uni) + 1
    N = sum(uni.values())
    for _, _, t in val:
        c = ch(t)
        for a, b in zip(c, c[1:]):
            pu = (uni[b] + 1) / (N + V)
            tot -= math.log((bi[a][b] + 8 * pu) / (sum(bi[a].values()) + 8))
            n += 1
    return tot / n


def train(steps=3000, dev="cpu"):
    import torch
    import torch.nn.functional as F
    from .model import Config, Transformer
    from .train_notes import HELD_OUT
    data = dataset()
    held = {f"beethoven_piano_sonatas/{h}" for h in HELD_OUT}
    tr, va = [d for d in data if d[0] not in held], [d for d in data if d[0] in held]
    cnt = Counter(x for _, _, t in tr for x in t)
    vocab = ["PAD", "UNK"] + sorted(x for x, n in cnt.items() if n >= 4)
    ix = {t: i for i, t in enumerate(vocab)}
    print(len(tr), "train phrases", len(va), "held-out; vocab", len(vocab), flush=True)
    enc = lambda t: np.pad([ix.get(x, 1) for x in t], (0, MAXLEN - len(t)))
    X, Xv = np.stack([enc(t) for *_, t in tr]), torch.tensor(np.stack([enc(t) for *_, t in va])).to(dev)
    w = np.array([{"classical": 2, "quartet": 1.5, "baroque": .6, "romantic": .5}.get(s, 4) for _, s, _ in tr])
    w = w / w.sum()
    is_ch = torch.tensor([t.startswith("C_") for t in vocab]).to(dev)
    m = Transformer(Config(len(vocab), 192, 4, 4, MAXLEN, 0.25)).to(dev)
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, weight_decay=0.1)
    rng, best, hist = np.random.default_rng(0), 1e9, []
    for step in range(steps):
        for g in opt.param_groups:
            g["lr"] = 1e-3 * min(1, (step + 1) / 200) * 0.5 * (1 + math.cos(math.pi * step / steps)) + 1e-5
        x = X[rng.choice(len(X), 64, p=w)]
        x = torch.tensor(x[:, : (x > 0).sum(1).max()]).to(dev)
        loss = F.cross_entropy(m(x[:, :-1]).flatten(0, 1), x[:, 1:].flatten().masked_fill(x[:, 1:].flatten() == 1, 0), ignore_index=0)
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
        opt.step()
        if step % 250 == 249:
            m.eval()
            with torch.no_grad():
                y = Xv[:, 1:]
                nll = F.cross_entropy(m(Xv[:, :-1]).transpose(1, 2), y, reduction="none")
                v, vc = nll[y > 1].mean().item(), nll[is_ch[y]].mean().item()
            m.train()
            hist.append(dict(step=step + 1, train=loss.item(), val=v, chord_nll=vc))
            print(hist[-1], flush=True)
            if v < best:
                best = v
                m.save(ROOT / "runs/planner.pt", vocab=vocab)
    b = min(hist, key=lambda h: h["val"])
    bg = bigram_nll(tr, va, ix)
    out = dict(history=hist, chord_perplexity=math.exp(b["chord_nll"]), bigram_perplexity=math.exp(bg))
    (ROOT / "results/planner.json").write_text(json.dumps(out, indent=1))
    print("chord perplexity: planner %.1f, bigram %.1f" % (out["chord_perplexity"], out["bigram_perplexity"]))


DOM = {(7, "M"), (7, "Mm7")}


class Planner:
    def __init__(self, path=None, batch=96, want=12):
        self.batch, self.want = batch, want                    # candidates sampled per round, valid plans wanted
        self.model = NPTransformer(path or ASSETS / "planner.npz")
        self.vocab = self.model.meta["vocab"]
        self.ix = {t: i for i, t in enumerate(self.vocab)}

    def _sample(self, head, n, temp, bars, bar_half):
        caches = [[] for _ in range(self.model.n)]
        lo = self.model(np.array([[self.ix[h] for h in head]] * n), caches)[:, -1]
        seqs, done, lp = [[] for _ in range(n)], [False] * n, np.zeros(n)
        for t in range(MAXLEN - len(head) - 1):
            lo[:, :2] = -1e9
            ls = lo - lo.max(1, keepdims=True)
            ls = ls - np.log(np.exp(ls).sum(1, keepdims=True))
            p = np.exp(ls / temp)
            p /= p.sum(1, keepdims=True)
            o = np.argsort(-p, 1)
            ps = np.take_along_axis(p, o, 1)
            ps[(ps.cumsum(1) - ps) > 0.93] = 0
            ps /= ps.sum(1, keepdims=True)
            pick = (ps.cumsum(1) < np.random.random((n, 1))).sum(1).clip(0, ps.shape[1] - 1)
            nx = o[np.arange(n), pick]
            l1 = ls[np.arange(n), nx]
            for i in range(n):
                if not done[i]:
                    w = self.vocab[nx[i]]
                    lp[i] += l1[i]
                    if w == "EOS":
                        done[i] = True
                    else:
                        seqs[i].append(w)
            if all(done):
                break
            lo = self.model(nx[:, None], caches, start=len(head) + t)[:, -1]
        return [(s, l / (len(s) + 1)) for s, d, l in zip(seqs, done, lp) if d]

    @staticmethod
    def parse(seq, mode) -> list[PlanChord] | None:
        bar, pos, key, out = 0, None, (0, mode), []
        for w in seq:
            f = w.split("_")
            if w == "|":
                bar, pos = bar + 1, None
            elif f[0] == "P":
                if pos is not None and int(f[1]) * HALF <= pos:
                    return None
                pos = int(f[1]) * HALF
            elif f[0] == "K":
                key = (int(f[1]), int(f[2]))
            elif f[0] == "C" and pos is not None:
                out.append(PlanChord(bar, pos, key, (int(f[1]), f[2], int(f[3]))))
            else:
                return None
        return out

    @staticmethod
    def valid(cs, bars, bar_len, cad, to, start_tonic, beat) -> bool:
        """Does the phrase do what theory says this kind of phrase does?"""
        if not cs or len(cs) < max(2, bars // 2) or cs[0].bar or cs[0].pos or cs[-1].bar != bars - 1:
            return False
        if any(c.pos >= bar_len or c.pos % beat for c in cs) or cs[-1].key != to:
            return False
        if cs[-1].pos > bar_len // 2 or len(cs) > 3 * bars:
            return False
        if start_tonic and not (cs[0].chord[0] == 0 and cs[0].chord[2] in (0, 3, 4) and cs[0].chord[1] == "Mm"[cs[0].key[1]]):
            return False
        gap = [(b.bar - a.bar) * bar_len + b.pos - a.pos for a, b in zip(cs, cs[1:])]
        if max(gap) > 2 * bar_len:
            return False
        a, z = cs[-2], cs[-1]
        pairs = Counter((x.chord, y.chord) for x, y in zip(cs, cs[1:]))
        if max(pairs.values()) > 2 or sum(x.chord == y.chord for x, y in zip(cs, cs[1:])):
            return False                          # rocking between two chords is not a phrase
        home_triad = "m" if to[1] else "M"
        dom = a.key == z.key and a.chord[:2] in DOM
        if cad == "PAC":
            return dom and a.chord[2] == 7 and z.chord == (0, home_triad, 0)
        if cad == "IAC":
            return dom and z.chord[:2] == (0, home_triad)
        if cad == "HC":
            return z.chord == (7, "M", 7) and a.chord[0] != 7
        if cad == "DC":
            return dom and z.chord[0] in (8, 9)
        return True

    def phrase(self, mode, meter, bars, cad, to=None, start_tonic=True, style="beethoven_middle", temp=0.95, want=None, seed_chords=None):
        """Return the planned chords for one phrase; picks a likely but not the most obvious valid sample."""
        to = to or (0, mode)
        num, den = map(int, meter.split("/"))
        bar_len = num * 4 * TPQ // den
        beat = TPQ * 3 // 2 if num % 3 == 0 and num > 3 else TPQ * 4 // den
        head = [f"STYLE_{style}", f"MODE_{mode}", f"METER_{meter}", f"BARS_{bars}", f"CAD_{cad}", f"TO_{to[0]}_{to[1]}"]
        seeded = []
        if seed_chords:                           # consequent phrases start like their antecedent
            cur = 0
            for c in seed_chords:
                while cur < c.bar:
                    seeded.append("|")
                    cur += 1
                seeded += [f"P_{c.pos // HALF}", "C_%d_%s_%d" % c.chord]
        good, want = [], want or self.want
        for _ in range(40):
            for s, lp in self._sample(head + seeded, self.batch, temp, bars, bar_len // HALF):
                cs = self.parse(seeded + s, mode)
                if cs and self.valid(cs, bars, bar_len, cad, to, start_tonic, beat):
                    div = len({c.chord for c in cs}) / len(cs)
                    good.append((lp + 0.6 * div, cs))
            if len(good) >= want:
                break
        if not good:
            raise RuntimeError(f"no valid phrase for {head}")
        good.sort(key=lambda g: -g[0])
        return random.choice(good[: max(1, len(good) // 3)])[1]


def describe(cs) -> str:
    out, bar, key = [], -1, None
    for c in cs:
        if c.bar != bar:
            out.append("|")
            bar = c.bar
        if c.key != key and key is not None:
            out.append(f"[{T._DEG[c.key[0]] if not c.key[1] else T._DEG[c.key[0]].lower()}:]")
        key = c.key
        out.append(T.chord_name(c.chord[0], c.chord[1], c.chord[2], c.key[1]))
    return " ".join(out)


if __name__ == "__main__":
    if "train" in sys.argv:
        train()
        from .npmodel import export
        export(["planner"])
    P = Planner()
    for a in [(1, "4/4", 8, "PAC"), (1, "4/4", 4, "HC"), (0, "3/4", 8, "PAC"), (0, "2/4", 8, "HC", (7, 0)), (1, "2/4", 8, "HC", (3, 0))]:
        try:
            print(a, describe(P.phrase(*a)))
        except RuntimeError as e:
            print(e)
