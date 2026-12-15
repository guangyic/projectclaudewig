"""What does a Beethoven phrase look like on the surface? Measured norms the critic judges against.

Every real phrase is measured for rhythm, melody and texture; a draft is penalised for lying
outside the range real phrases occupy, in either direction. Dull is as wrong as chaotic.
"""
from __future__ import annotations
import bisect
from collections import defaultdict
import json
import numpy as np
from .corpus import BEETHOVEN, ROOT, TPQ, Score, load_all
from .tokens import RATES, hand_rates, period_of


def bar_lists(s: Score):
    st = [b.on for b in s.bars]
    out = [[] for _ in s.bars]
    for n in s.notes:
        out[max(0, bisect.bisect_right(st, n.on) - 1)].append(n)
    return out


def surface(bars) -> dict:
    """bars: list of note lists (absolute onsets)."""
    ns = [n for b in bars for n in b]
    by = defaultdict(list)
    for n in ns:
        by[n.on, n.hand].append(n.pitch)
    rh, lh = sorted(o for o, h in by if h == 0), sorted(o for o, h in by if h == 1)
    if len(rh) < 4 or len(lh) < 2:
        return {}
    top = [max(by[o, 0]) for o in rh]
    iv = np.abs(np.diff(top))
    ioi = np.diff(rh)
    blocks = [tuple(sorted(by[o, 0])) for o in rh]
    lb = [tuple(sorted(by[o, 1])) for o in lh]
    p = np.unique(ioi, return_counts=True)[1] / len(ioi)
    both = len(set(rh) & set(lh)) / len(set(rh) | set(lh))
    q = len(bars)
    return {
        "melody repeats note": float((iv == 0).mean()),
        "melody steps": float(((iv > 0) & (iv <= 2)).mean()),
        "melody range": float(max(top) - min(top)),
        "melody variety": len(set(top)) / q,
        "rhythm variety": float(-(p * np.log2(p)).sum()),
        "chord thickness RH": len([n for n in ns if n.hand == 0]) / len(rh),
        "chord thickness LH": len([n for n in ns if n.hand == 1]) / len(lh),
        "RH literal repeats": float(np.mean([a == b for a, b in zip(blocks, blocks[1:])])),
        "LH literal repeats": float(np.mean([a == b for a, b in zip(lb, lb[1:])])) if len(lb) > 1 else 0.0,
        "hands together": both,
        "hand distance": float(np.mean(top) - np.mean([min(by[o, 1]) for o in lh])),
        "melody height": float(np.mean(top)),
    }


def phrases(s: Score):
    st, B = [b.on for b in s.bars], bar_lists(s)
    for p in s.phrases:
        a, z = bisect.bisect_right(st, p.start) - 1, bisect.bisect_right(st, p.end) - 1
        if p.start > s.bars[a].on + s.bars[a].length // 2:
            a += 1
        if 3 <= z - a + 1 <= 12:
            yield p, s.bars[a:z + 1], B[a:z + 1]


def sonatas(period=None):
    """Beethoven's sonata movements, human-annotated and automatically labelled, optionally of one period."""
    return [s for s in load_all(BEETHOVEN) if period is None or period_of(s.name) == period]


def measure(period=None):
    rows = [m for s in sonatas(period) for _, _, b in phrases(s) if (m := surface(b))]
    out = {k: [float(np.percentile([r[k] for r in rows], q)) for q in (5, 20, 50, 80, 95)] for k in rows[0]}
    if period is None:
        (ROOT / "results").mkdir(exist_ok=True)
        (ROOT / "results/norms.json").write_text(json.dumps(out, indent=1))
    return out


def oddness(m: dict, norms: dict) -> dict:
    """0 inside the central 60% of real phrases, 1 at the 5th/95th percentile, growing beyond."""
    out = {}
    for k, v in m.items():
        p5, p20, _, p80, p95 = norms[k]
        if v < p20:
            o = (p20 - v) / max(1e-2, p20 - p5)
        elif v > p80:
            o = (v - p80) / max(1e-2, p95 - p80)
        else:
            continue
        out[k] = float(min(o, 3.0))
    return out


def textures(period=None):
    """Bar-by-bar (right, left) activity of every real phrase, as templates for new ones."""
    out = []
    for s in sonatas(period):
        for p, bars, B in phrases(s):
            r = [hand_rates(b, x.length) for b, x in zip(B, bars)]
            busy = np.mean([RATES[a] + RATES[b] for a, b in r])
            if all(a + b > 0 for a, b in r):
                out.append(dict(meter=f"{bars[0].num}/{bars[0].den}", cad=p.cadence, rates=r, busy=float(busy)))
    return out


if __name__ == "__main__":
    for k, v in measure().items():
        print(f"{k:22s}", [round(x, 2) for x in v])
    t = textures()
    print(len(t), "phrase textures; busy percentiles", np.percentile([x["busy"] for x in t], [5, 20, 50, 80, 95]).round(2))
    for m in ("4/4", "2/2", "3/4", "2/4", "6/8"):
        z = [x["busy"] for x in t if x["meter"] == m]
        print(m, len(z), round(float(np.median(z)), 2))
