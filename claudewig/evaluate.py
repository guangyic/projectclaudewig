"""Compare generated music with held-out Beethoven, with the 2017 network, and with its own ablation.

Every piece is cut into 4-bar windows. `in range` is the share of surface measurements that fall
inside the 5th-95th percentile of real Beethoven phrases (90% by construction for the corpus itself).
"""
from __future__ import annotations
import argparse
import json
import pickle
from pathlib import Path
import numpy as np
from .analysis import note_stats
from .corpus import ROOT, load_all
from .norms import bar_lists, measure, surface
from .originality import build


def windows(s, norms, n=4):
    B = bar_lists(s)
    out = []
    for i in range(0, len(B) - n + 1, n):
        m = surface(B[i:i + n])
        if m:
            out.append({k: norms[k][0] <= v <= norms[k][4] for k, v in m.items()})
    return out


def summary(scores, norms, idx):
    w = [x for s in scores for x in windows(s, norms)]
    r = {"pieces": len(scores), "windows": len(w), "in range": round(float(np.mean([np.mean(list(x.values())) for x in w])), 3)}
    r["by measure"] = {k: round(float(np.mean([x[k] for x in w])), 2) for k in w[0]}
    st = [note_stats(s) for s in scores if s.chords]
    if st:
        r["harmony"] = {k: round(float(np.mean([x[k] for x in st if k in x])), 3) for k in st[0]}
    mel = [idx[0].longest(s) for s in scores]
    tex = [idx[1].longest(s) for s in scores]
    r["longest melodic match (notes)"] = [m["longest"] for m in mel]
    r["melodic match sources"] = [m["source"] for m in mel]
    r["longest full-texture match (events)"] = [m["longest"] for m in tex]
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pieces", type=int, default=6)
    ap.add_argument("--reuse", action="store_true")
    a = ap.parse_args()
    from .compose import Composer
    mi, ti, held = build()
    norms = measure()
    cache = ROOT / "runs/eval.pkl"
    if a.reuse and cache.exists():
        groups = pickle.loads(cache.read_bytes())
    else:
        groups = {"held-out Beethoven": held}
        jobs = [("sonata", 0, 1, "middle"), ("adagio", 8, 0, "early"), ("minuet", 2, 0, "late"),
                ("sonata", 5, 1, "early"), ("sonata", 10, 0, "late"), ("adagio", 4, 0, "middle")][: a.pieces]
        for label, kw in (("Claudewig", {}), ("Claudewig, no theory steering or critic", dict(drafts=1, theory=False))):
            out = []
            for i, (f, t, m, period) in enumerate(jobs):
                c = Composer(seed=100 + i, period=period, **kw)
                for k in range(4):
                    try:
                        out.append(c.compose(f, t, m, verbose=False)[0])
                        break
                    except RuntimeError as e:
                        print("retry", e)
            groups[label] = out
        old = ROOT / "output/ludwig2017.pkl"
        if old.exists():
            groups["Ludwig 2017"] = [pickle.loads(old.read_bytes())]
        cache.write_bytes(pickle.dumps(groups))
    res = {k: summary(v, norms, (mi, ti)) for k, v in groups.items()}
    (ROOT / "results/evaluation.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    main()
