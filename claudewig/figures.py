"""Figures for docs/: the harmony study and how pianists shape a phrase."""
import json
import pickle
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from .corpus import CACHE, ROOT, load_all
from .perform_data import FEATS, TARGETS

INK, A, B, GRID = "#2b2a28", "#c2552d", "#2f5d8a", "#e6e3dd"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#999", "axes.labelcolor": INK, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 130})
IMG = ROOT / "docs/img"


def transitions():
    S = load_all(["beethoven_piano_sonatas"])
    lab = {0: ["I", "I6", "ii6", "IV", "V", "V7", "V65", "V43", "V2", "viio6", "vi"],
           1: ["i", "i6", "iio6", "iv", "V", "V7", "V65", "V43", "V2", "viio7", "VI"]}
    fig, ax = plt.subplots(1, 2, figsize=(12, 5.4), constrained_layout=True)
    for m, a in enumerate(ax):
        L = lab[m]
        M, tot = np.zeros((len(L), len(L))), np.zeros(len(L))
        for s in S:
            for c, d in zip(s.chords, s.chords[1:]):
                if c.mode == m == d.mode and c.tonic == d.tonic and c.name in L and c.name != d.name:
                    tot[L.index(c.name)] += 1
                    if d.name in L:
                        M[L.index(c.name), L.index(d.name)] += 1
        M /= tot[:, None]
        a.imshow(M, cmap="Oranges", vmin=0, vmax=.6)
        for i in range(len(L)):
            for j in range(len(L)):
                if M[i, j] >= .05:
                    a.text(j, i, f"{M[i, j]*100:.0f}", ha="center", va="center", fontsize=8, color="white" if M[i, j] > .35 else INK)
        a.set_xticks(range(len(L)), L)
        a.set_yticks(range(len(L)), L)
        a.set(title=("Major keys", "Minor keys")[m], xlabel="next chord", ylabel="from")
        a.spines[:].set_visible(False)
        a.tick_params(length=0)
    fig.suptitle("Where Beethoven's chords go next (% of moves to a different chord)", x=.01, ha="left", weight="bold")
    fig.savefig(IMG / "transitions.png")


def phrase_shape():
    D = [d for d in pickle.loads((CACHE / "performances.pkl").read_bytes()) if d["joined"]]
    X, Y = np.concatenate([d["x"] for d in D]), np.concatenate([d["y"] for d in D])
    c, t = {k: i for i, k in enumerate(FEATS)}, {k: i for i, k in enumerate(TARGETS)}
    z, known = X[:, c["phrase_to"]] * 8, X[:, c["phrase_known"]] > 0
    bs = np.arange(12, -1, -1)
    slow = [(2 ** (Y[known & (np.abs(z - b) < .26), t["tempo"]].mean() / 4) - 1) * 100 for b in bs]
    vel = [Y[known & (np.abs(z - b) < .26), 0].mean() * 20 + 64 for b in bs]
    r = json.loads((ROOT / "results/theory.json").read_text())["beethoven_sonatas"]
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.6), constrained_layout=True)
    k = [(a, b) for a, b in r["phrase_bars"] if a <= 16]
    ax[0].bar([a for a, _ in k], [b for _, b in k], color=[A if a in (4, 8) else "#d9c9bd" for a, _ in k])
    ax[0].set(title="Phrase lengths peak at 4 and 8 bars", xlabel="bars", ylabel="phrases", xticks=range(2, 17, 2))
    ax[1].plot(bs, slow, color=A, lw=2.2, marker="o", ms=4)
    ax[1].set(title="Pianists broaden into the cadence", xlabel="quarter notes before phrase end", ylabel="beat length vs. median (%)", ylim=(0, None))
    ax[2].plot(bs, vel, color=B, lw=2.2, marker="o", ms=4)
    ax[2].set(title="...and play softer as they arrive", xlabel="quarter notes before phrase end", ylabel="mean MIDI velocity")
    for a in ax[1:]:
        a.invert_xaxis()
    for a in ax:
        a.grid(axis="y", color=GRID)
        a.set_axisbelow(True)
    fig.savefig(IMG / "phrases.png")
    (ROOT / "results/phrase_shape.json").write_text(json.dumps(dict(quarters_before_end=bs.tolist(), slowing_pct=np.round(slow, 1).tolist(), velocity=np.round(vel, 1).tolist(), performances=len(D)), indent=1))


if __name__ == "__main__":
    transitions()
    phrase_shape()
