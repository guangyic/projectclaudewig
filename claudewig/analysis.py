"""Corpus study of Beethoven's harmony: which chords follow which, how phrases are built,
how they cadence, how fast the harmony moves and where the music modulates.

`python -m claudewig.analysis` writes results/theory.json, which docs/THEORY.md reports.
"""
from __future__ import annotations
import bisect
import json
from collections import Counter, defaultdict
import numpy as np
from . import theory as T
from .corpus import ROOT, TPQ, load_all, Score

FUNC = {"T": "tonic", "S": "pre-dominant", "D": "dominant", "A": "applied / chromatic"}


def rel(c):
    """Chord as (root, type, bass) relative to the local tonic: the planner's alphabet."""
    return (c.root - c.tonic) % 12, c.ctype, (c.bass - c.tonic) % 12


def function(c) -> str:
    r, t, _ = rel(c)
    if t in ("It", "Ger", "Fr"):
        return "S"
    if (r, t) in ((7, "M"), (7, "Mm7"), (11, "o"), (11, "o7"), (11, "%7")):
        return "D"
    if r in (0, 9 if c.mode == T.MAJOR else 8) and t in ("M", "m", "MM7", "mm7"):
        return "T"
    if r in (2, 5) and t in ("M", "m", "o", "%7", "mm7", "MM7") and not (r == 2 and t == "M"):
        return "S"
    return "A"


def phrase_chords(s: Score):
    """Yield (phrase, chords, length in bars, bars of harmonic rhythm) for each phrase."""
    starts, ons = [b.on for b in s.bars], [c.on for c in s.chords]
    for p in s.phrases:
        cs = s.chords[bisect.bisect_left(ons, p.start): bisect.bisect_right(ons, p.end)]
        if len(cs) >= 2:
            a, z = bisect.bisect_right(starts, p.start) - 1, bisect.bisect_right(starts, p.end) - 1
            if p.start > s.bars[a].on + s.bars[a].length // 2:
                a += 1
            yield p, cs, z - a + 1


def study(scores: list[Score], top=15) -> dict:
    uni, bi, tri, cadf, lens, open_, rhythm = (Counter() for _ in range(7))
    fn, keys, modul, by_cad = Counter(), {0: Counter(), 1: Counter()}, {0: Counter(), 1: Counter()}, defaultdict(Counter)
    nct_res = [0, 0]
    for s in scores:
        for c, d in zip(s.chords, s.chords[1:]):
            uni[c.name] += 1
            keys[s.home[1]][((c.tonic - s.home[0]) % 12, c.mode)] += d.on - c.on
            if (c.tonic, c.mode) == (d.tonic, d.mode):
                if c.name != d.name:
                    bi[c.name, d.name] += 1
                    fn[function(c), function(d)] += 1
            else:
                modul[c.mode][((d.tonic - c.tonic) % 12, d.mode)] += 1
            rhythm[round((d.on - c.on) / TPQ * 2) / 2] += 1
        for p, cs, bars in phrase_chords(s):
            lens[bars] += 1
            cadf[p.cadence or "none"] += 1
            names = [c.name for i, c in enumerate(cs) if i == 0 or c.name != cs[i - 1].name]
            open_[tuple(names[:4])] += 1
            if p.cadence:
                by_cad[p.cadence][tuple(names[-4:])] += 1
            for i in range(len(names) - 3):
                tri[tuple(names[i:i + 4])] += 1
    out_of = Counter()
    for (a, _), n in bi.items():
        out_of[a] += n
    kn = lambda k: f"{T._DEG[k[0]] if k[1] == 0 else T._DEG[k[0]].lower()}"
    share = lambda c, n=top: [[(" ".join(k) if isinstance(k, tuple) else k), v, round(v / sum(c.values()), 4)] for k, v in c.most_common(n)]
    h = np.array(list(uni.values())) / sum(uni.values())
    return dict(
        pieces=len(scores), notes=sum(len(s.notes) for s in scores), chords=sum(uni.values()),
        phrases=sum(lens.values()), distinct_chords=len(uni), chord_entropy_bits=round(float(-(h * np.log2(h)).sum()), 2),
        chords_top=share(uni), progressions=[[a, b, n, round(n / out_of[a], 3)] for (a, b), n in bi.most_common(25)],
        next_chord={a: [[b, round(n / out_of[a], 3)] for (x, b), n in bi.most_common() if x == a][:5] for a, _ in uni.most_common(10)},
        function_flow={f"{a}>{b}": round(n / sum(v for (x, _), v in fn.items() if x == a), 3) for (a, b), n in sorted(fn.items())},
        chord_phrases=share(tri, 25), openings=share(open_), endings={k: share(v, 6) for k, v in by_cad.items()},
        cadences=share(cadf), phrase_bars=sorted((k, v) for k, v in lens.items() if k <= 24),
        harmonic_rhythm_beats=share(rhythm, 10),
        keys_visited={("major", "minor")[m]: [[kn(k), round(v / sum(c.values()), 3)] for k, v in c.most_common(8)] for m, c in keys.items()},
        modulations={("major", "minor")[m]: [[kn(k), v] for k, v in c.most_common(8)] for m, c in modul.items()})


def note_stats(s: Score, window=None) -> dict:
    """Surface measurements used both to describe the corpus and to judge generated phrases."""
    ons = [c.on for c in s.chords]
    r = defaultdict(list)
    by_on = defaultdict(list)
    for n in s.notes:
        by_on[n.on].append(n)
    starts = [b.on for b in s.bars]
    prev = None
    top_line, bass_line = [], []
    for on in sorted(by_on):
        j = bisect.bisect_right(ons, on) - 1
        if j < 0:
            continue
        c, ns = s.chords[j], by_on[on]
        b = s.bars[max(0, bisect.bisect_right(starts, on) - 1)]
        strong = (on - b.on) % TPQ == 0
        for n in ns:
            r["chord_tone_strong" if strong else "chord_tone_weak"].append(n.pitch % 12 in c.pcs)
            r["scale_or_chord"].append(n.pitch % 12 in c.pcs | T.scale_pcs(c.tonic, c.mode))
        for h in (0, 1):
            ps = [n.pitch for n in ns if n.hand == h]
            if len(ps) > 1:
                r["span_over_tenth"].append(max(ps) - min(ps) > 16)
        if on in ons:
            lo = min(ns, key=lambda n: n.pitch)
            r["bass_matches"].append(lo.pitch % 12 == c.bass)
        rh = [n.pitch for n in ns if n.hand == 0]
        lh = [n.pitch for n in ns if n.hand == 1]
        if rh:
            top_line.append((on, max(rh), c))
        if rh and lh:
            cur = (max(rh), min(lh))
            if prev and cur[0] != prev[0] and cur[1] != prev[1]:
                iv, pv = (cur[0] - cur[1]) % 12, (prev[0] - prev[1]) % 12
                same = (cur[0] > prev[0]) == (cur[1] > prev[1])
                r["parallel_5_8"].append(bool(same and iv == pv and iv in (0, 7)))
            prev = cur
    for (o1, p1, c1), (o2, p2, _), in zip(top_line, top_line[1:]):
        r["melodic_step"].append(0 < abs(p1 - p2) <= 2)
        r["melodic_leap_gt8ve"].append(abs(p1 - p2) > 12)
        if p1 % 12 not in c1.pcs:
            r["dissonance_resolved_by_step"].append(abs(p1 - p2) <= 2)
    return {k: float(np.mean(v)) for k, v in r.items()}


def main():
    S = load_all()
    B = [s for s in S if s.corpus == "beethoven_piano_sonatas"]
    res = {"beethoven_sonatas": study(B), "mozart_sonatas": study([s for s in S if s.corpus == "mozart_piano_sonatas"]),
           "chopin_mazurkas": study([s for s in S if s.corpus == "chopin_mazurkas"])}
    st = [note_stats(s) for s in B]
    res["beethoven_surface"] = {k: [round(float(np.mean([x[k] for x in st if k in x])), 4), round(float(np.std([x[k] for x in st if k in x])), 4)] for k in st[0]}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/theory.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    b = main()
    print(json.dumps({k: v for k, v in b["beethoven_sonatas"].items()}, indent=None)[:7000])
    print(b["beethoven_surface"])
