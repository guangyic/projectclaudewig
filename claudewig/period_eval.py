"""Did the note model learn three periods, or one Beethoven?

For every held-out movement, measure how well the model predicts its notes when told each period in
turn. If the periods were learned, the movement's true period should fit best. Writes
results/periods.json.
"""
from __future__ import annotations
import json
import numpy as np
from .corpus import ROOT, load_all
from .npmodel import ASSETS, NPTransformer
from .tokens import ID, PERIODS, VOCAB, encode, period_of
from .train_notes import is_held_out


def main(windows=6, length=640):
    net = NPTransformer(ASSETS / "notes.npz")
    notes = np.array([t.split("_")[0] in ("PITCH", "DUR", "POS") for t in VOCAB])
    rows = []
    for s in [x for x in load_all(["beethoven_piano_sonatas"]) if is_held_out(x)]:
        t, bars = encode(s)
        starts = [b for b in bars[:: max(1, len(bars) // windows)] if len(t) - b > 300][:windows]
        nll = {}
        for p in PERIODS:
            out = []
            for a in starts:
                x = np.array([t[0], ID[f"COMP_beethoven_{p}"]] + t[a:a + length])
                lo = net(x[None, :-1])[0]
                lo = lo - lo.max(-1, keepdims=True)
                lp = (lo - np.log(np.exp(lo).sum(-1, keepdims=True)))[np.arange(len(x) - 1), x[1:]]
                out.append(-lp[notes[x[1:]]].mean())
            nll[p] = round(float(np.mean(out)), 4)
        best = min(nll, key=nll.get)
        rows.append(dict(movement=s.name, period=period_of(s.name), nll=nll, best=best))
        print(rows[-1], flush=True)
    acc = float(np.mean([r["best"] == r["period"] for r in rows]))
    gap = float(np.mean([np.mean([v for k, v in r["nll"].items() if k != r["period"]]) - r["nll"][r["period"]] for r in rows]))
    out = dict(movements=rows, true_period_fits_best=acc, mean_advantage_nats=round(gap, 4))
    (ROOT / "results/periods.json").write_text(json.dumps(out, indent=1))
    print("true period fits best in", acc, "of held-out movements; mean advantage", gap)


if __name__ == "__main__":
    main()
