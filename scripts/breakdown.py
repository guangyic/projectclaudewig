"""Draw one phrase going through the pipeline: the harmony plan, eight drafts of notes, and the critic's verdict.

    .venv/bin/python scripts/breakdown.py        -> docs/img/breakdown.png
"""
import random
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from claudewig import theory as T                       # noqa: E402
from claudewig.compose import Composer, PhraseOut, to_score   # noqa: E402
from claudewig.corpus import Bar, Chord, TPQ            # noqa: E402

SEED, BARS, TONIC, MODE, CAD = 7, 8, 0, 1, "PAC"         # an 8-bar phrase in C minor ending on a full cadence
INK, RED, BLUE, GOLD, MUTED = "#1f1b16", "#8a2c1c", "#2f4d6b", "#c9a24f", "#b9ae9f"

random.seed(SEED)
np.random.seed(SEED)
comp = Composer(seed=SEED, drafts=8, period="middle")
comp.bar = Bar(0, 4 * TPQ, 4, 4)
L = comp.bar.length

pl = comp.plan.phrase(MODE, "4/4", BARS, CAD, (0, MODE), True, style="beethoven_middle")
chords = [[] for _ in range(BARS)]
for c in pl:
    t = (TONIC + c.key[0]) % 12
    chords[c.bar].append(Chord(c.pos, t, c.key[1], (t + c.chord[0]) % 12, c.chord[1], (t + c.chord[2]) % 12))
rates = comp.texture(BARS, 4.0, CAD)
drafts = comp.draft(comp.context([], None), chords, rates, CAD, [])
judged = sorted(((*comp.judge(n, chords, CAD, lp, TONIC, MODE), n) for n, lp in drafts), key=lambda x: -x[0])
judged = [j for j in judged if j[0] > -50]
print("scores:", [round(float(j[0]), 2) for j in judged])

flat = [(b * L + c.on, c) for b, bar in enumerate(chords) for c in bar]
SECONDARY = {"I7": "V7/iv", "I65": "V65/iv", "I43": "V43/iv", "I42": "V42/iv"}   # a major tonic seventh in minor leads to iv
label = lambda c: SECONDARY.get(c.name, c.name) if c.mode == 1 else c.name


def chord_at(t):
    cur = flat[0][1]
    for on, c in flat:
        if on <= t:
            cur = c
    return cur


fig = plt.figure(figsize=(15, 11.5))
gs = fig.add_gridspec(4, 2, height_ratios=[0.55, 2.2, 2.2, 2.0], width_ratios=[3.2, 1], hspace=0.55, wspace=0.12)
fig.suptitle("One phrase, start to finish: 8 bars in C minor ending on a full cadence", x=0.01, ha="left",
             fontsize=17, weight="bold", color=INK)

# 1. the plan
ax = fig.add_subplot(gs[0, :])
ax.set_title("① Harmony planner: chooses the chords before any note is written", loc="left", fontsize=12.5, color=INK)
for i, (on, c) in enumerate(flat):
    end = flat[i + 1][0] if i + 1 < len(flat) else BARS * L
    ax.add_patch(Rectangle((on, 0), end - on - 8, 1, color=RED if c.root == c.tonic else "#e9d6c8", lw=0))
    ax.text((on + end) / 2, 0.5, label(c), ha="center", va="center", fontsize=12, weight="bold",
            color="white" if c.root == c.tonic else INK)
ax.set_xlim(0, BARS * L); ax.set_ylim(0, 1); ax.axis("off")
for b in range(BARS + 1):
    ax.text(b * L, -0.25, str(b + 1) if b < BARS else "", fontsize=9, color=MUTED, va="top")


def roll(ax, notes, title, score):
    s = to_score([PhraseOut(None, chords, notes, [], CAD)], comp.bar, (TONIC, MODE))
    lo = min(n.pitch for n in s.notes) - 2; hi = max(n.pitch for n in s.notes) + 2
    for b in range(BARS + 1):
        ax.axvline(b * L, color="#eee6d8", lw=1, zorder=0)
    good = bad = 0
    for n in s.notes:
        c = chord_at(n.on)
        fits = n.pitch % 12 in c.pcs
        strong = n.on % TPQ == 0
        col = (RED if n.hand == 0 else BLUE) if fits else GOLD
        if strong:
            good += fits; bad += not fits
        ax.add_patch(Rectangle((n.on, n.pitch - 0.4), max(n.dur - 6, 8), 0.8, color=col, lw=0, alpha=0.95))
    ax.set_xlim(0, BARS * L); ax.set_ylim(lo, hi)
    ax.set_xticks([b * L for b in range(BARS)]); ax.set_xticklabels(range(1, BARS + 1), fontsize=9, color=MUTED)
    ax.set_yticks([p for p in range(lo, hi) if p % 12 == 0]); ax.set_yticklabels([f"C{p // 12 - 1}" for p in range(lo, hi) if p % 12 == 0], fontsize=9, color=MUTED)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.set_title(f"{title}   critic score {score:+.2f}   ·   {good / max(1, good + bad):.0%} of beat notes in the chord",
                 loc="left", fontsize=12, color=INK)


best, worst = judged[0], judged[-1]
roll(fig.add_subplot(gs[1, 0]), best[2], "② Note model, the draft the critic kept:", best[0])
roll(fig.add_subplot(gs[2, 0]), worst[2], "    …and the draft it ranked last:", worst[0])

# legend
lg = fig.add_subplot(gs[1, 1]); lg.axis("off")
for i, (col, lab) in enumerate([(RED, "right hand, in the chord"), (BLUE, "left hand, in the chord"),
                                (GOLD, "outside the chord (passing,\nneighbour or wrong)")]):
    lg.add_patch(Rectangle((0.02, 0.8 - i * 0.22), 0.12, 0.07, color=col, transform=lg.transAxes))
    lg.text(0.18, 0.835 - i * 0.22, lab, transform=lg.transAxes, va="center", fontsize=11, color=INK)
lg2 = fig.add_subplot(gs[2, 1]); lg2.axis("off")
lg2.text(0.02, 0.95, "The note model writes eight drafts\nover the same chords, each with\nthe rhythmic profile of a real\nBeethoven phrase.",
        transform=lg2.transAxes, fontsize=10.5, color="#6b6258", va="top")
lg2.text(0.02, 0.35, "The last-ranked draft fits the\nchords almost perfectly, but it\nholds and repeats: the critic\npenalises dull as much as wrong.",
         transform=lg2.transAxes, fontsize=10.5, color=RED, va="top")

# 3. critic
ax = fig.add_subplot(gs[3, :])
ax.set_title("③ Critic: every draft scored against habits measured in real middle-period Beethoven (higher is better)",
             loc="left", fontsize=12.5, color=INK)
labels = [f"draft {i + 1}" for i in range(len(judged))]
scores = [float(j[0]) for j in judged]
ax.barh(labels[::-1], scores[::-1], color=[RED if i == 0 else MUTED for i in range(len(judged))][::-1], height=0.62)
for i, j in enumerate(judged):
    why = {k: v for k, v in j[1].items() if k not in ("cadence", "logprob") and v > 0.02}
    top = sorted(why.items(), key=lambda kv: -kv[1])[:2]
    note = ("kept · " if i == 0 else "") + ("lost points for " + ", ".join(k for k, _ in top) if top else "no notable faults") \
        + (" · cadence lands" if j[1].get("cadence", 0) >= 1 else "")
    y = len(judged) - 1 - i
    ax.text(max(scores[i], 0) + 0.04, y, note, va="center", fontsize=9.5, color=INK if i == 0 else "#6b6258")
ax.axvline(0, color=INK, lw=0.8)
ax.set_xlim(min(-0.5, min(scores) - 0.2), max(scores) + 2.6)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
ax.tick_params(labelsize=9.5)

out = ROOT / "docs/img/breakdown.png"
fig.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
print("wrote", out)
