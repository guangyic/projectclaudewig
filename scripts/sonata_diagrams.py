"""Diagrams and a listening guide for the full sonata (reads output/grand_sonata/sonata.json).

  .venv/bin/python scripts/sonata_diagrams.py
Writes docs/grand_sonata/: form.png, keys.png, energy.png, themes.png, harmony.png and README.md.
"""
from __future__ import annotations
import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Arc, Patch, Rectangle  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from claudewig import theory as T  # noqa: E402

SRC = ROOT / "output/grand_sonata/sonata.json"
DOCS = ROOT / "docs/grand_sonata"
INK, MUTED, RULE = "#222222", "#6b6b6b", "#e4e1da"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False})

# keys coloured by where they sit against the home key: home family warm, flat side blue, sharp side green
FIFTHS = {0: 0, 7: 1, 2: 2, 9: 3, 4: 4, 11: 5, 6: 6, 1: -5, 8: -4, 3: -3, 10: -2, 5: -1}


def mmss(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


def key_of(mv, r):
    return ((mv["tonic"] + r["key"][0]) % 12, r["key"][1])


def fifths(tonic, mode, home):
    """Distance on the circle of fifths from the sonata's home key, by key signature."""
    sig = lambda t, m: FIFTHS[(t + (3 if m == 1 else 0)) % 12]      # a minor key shares its relative major's signature
    d = sig(tonic, mode) - sig(*home)
    return (d + 6) % 12 - 6


def palette(keys, home):
    out = {}
    for k in keys:
        f = fifths(*k, home)
        if k == home:
            out[k] = "#b8432f"
        elif f == 0:
            out[k] = "#d9825b" if k[1] == 0 else "#c25a3c"
        elif f < 0:
            out[k] = plt.cm.Blues(0.35 + 0.12 * min(4, -f))
        else:
            out[k] = plt.cm.Greens(0.35 + 0.12 * min(4, f))
    return out


def form_map(S, home):
    keys = sorted({key_of(m, r) for m in S["movements"] for r in m["phrases"]}, key=lambda k: fifths(*k, home))
    col = palette(keys, home)
    fig, axes = plt.subplots(3, 1, figsize=(17, 8.6), constrained_layout=True)
    for ax, m in zip(axes, S["movements"]):
        ph, end = m["phrases"], m["seconds"]
        for i, r in enumerate(ph):
            a = r["seconds"]
            b = ph[i + 1]["seconds"] if i + 1 < len(ph) else end
            k = key_of(m, r)
            repeat = bool(r["copy"])
            ax.add_patch(Rectangle((a, 0.25), b - a, 0.5, fc=col[k], ec="white", lw=1.2, alpha=0.55 if repeat else 0.95,
                                   hatch="///" if repeat else None))
            if b - a > 7:
                ax.text((a + b) / 2, 0.5, r["name"], ha="center", va="center", fontsize=7, color="white" if not repeat else INK)
            if r["section"]:
                ax.plot([a, a], [0.78, 1.02], color=INK, lw=0.8)
                ax.text(a + 0.8, 1.04, r["section"], fontsize=7.2, rotation=24, ha="left", va="bottom", color=INK)
            if r["cadence"] == "PAC" and not repeat:
                ax.plot(b, 0.2, marker="^", ms=4, color=INK)
        ax.set(xlim=(0, end), ylim=(0, 1.95), yticks=[])
        ax.set_xticks(np.arange(0, end, 60), [mmss(t) for t in np.arange(0, end, 60)])
        ax.spines["left"].set_visible(False)
        ax.set_title(f"{m['title']}  ·  {m['key']}  ·  {m['meter']}, ♩ = {m['bpm']}  ·  {m['bars']} bars, {mmss(m['seconds'])}",
                     loc="left", fontsize=10.5, weight="bold", color=INK)
    hand = [Patch(fc=col[k], label=T.key_name(*k)) for k in keys]
    hand += [Patch(fc="white", ec=MUTED, hatch="///", label="repeat or restatement (copied)")]
    fig.legend(handles=hand, loc="lower center", ncol=min(9, len(hand)), frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.045))
    fig.suptitle(f"{S['title']}: form and keys (▲ = full cadence)", x=0.01, ha="left", fontsize=13, weight="bold")
    fig.savefig(DOCS / "form.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def key_journey(S, home):
    fig, ax = plt.subplots(figsize=(17, 4.4), constrained_layout=True)
    names, last = [], None
    for m in S["movements"]:
        xs, ys = [], []
        for r in m["phrases"]:
            k = key_of(m, r)
            t = (m["start"] + r["seconds"]) / 60
            xs.append(t)
            ys.append(fifths(*k, home) + (0.18 if k[1] == 0 else -0.18))
            if k != last:
                names.append((t, ys[-1], T.key_name(*k)))
                last = k
        xs.append((m["start"] + m["seconds"]) / 60)
        ys.append(ys[-1])
        ax.step(xs, ys, where="post", color="#b8432f", lw=2)
        ax.axvspan(m["start"] / 60, (m["start"] + m["seconds"]) / 60, color=RULE, alpha=0.35 if m["number"] % 2 else 0.0, lw=0)
        ax.text(m["start"] / 60 + 0.1, 4.6, m["title"], fontsize=9.5, weight="bold", color=INK)
    for i, (t, y, n) in enumerate(names):
        ax.annotate(n, (t, y), xytext=(2, 7 if i % 2 else -12), textcoords="offset points", fontsize=7, color=INK)
    ax.axhline(0, color=MUTED, lw=0.6, ls=":")
    ax.set(ylim=(-5.4, 5.4), xlim=(0, S["seconds"] / 60), xlabel="minutes",
           ylabel="flat side  ←  fifths from home  →  sharp side")
    ax.set_yticks(range(-5, 6))
    ax.set_title(f"The key journey: each step is a key change; major keys sit just above the line, minor just below",
                 loc="left", fontsize=11, weight="bold", color=INK)
    fig.savefig(DOCS / "keys.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def energy(S):
    fig, axes = plt.subplots(3, 1, figsize=(17, 8), constrained_layout=True)
    for ax, m in zip(axes, S["movements"]):
        n = np.array(m["notes"], float)
        on, vel = n[:, 0], n[:, 3]
        grid = np.arange(0, m["seconds"], 0.5)
        win = 3.0
        loud = np.array([vel[(on > t - win) & (on <= t + win)].mean() if ((on > t - win) & (on <= t + win)).any() else np.nan for t in grid])
        dens = np.array([((on > t - win) & (on <= t + win)).sum() / (2 * win) for t in grid])
        ax.fill_between(grid, 0, dens, color="#2f5d8a", alpha=0.18, lw=0)
        ax.plot(grid, dens, color="#2f5d8a", lw=1, label="notes per second")
        ax.set_ylabel("notes per second", color="#2f5d8a")
        a2 = ax.twinx()
        a2.plot(grid, loud, color="#b8432f", lw=1.6, label="loudness (mean velocity)")
        a2.set_ylabel("velocity", color="#b8432f")
        a2.set_ylim(20, 120)
        a2.spines["top"].set_visible(False)
        for r in m["phrases"]:
            if r["section"]:
                ax.axvline(r["seconds"], color=RULE, lw=1, zorder=0)
                ax.text(r["seconds"] + 0.5, ax.get_ylim()[1] * 0.97 if False else dens.max() * 1.02, r["section"].split(":")[0][:28],
                        fontsize=6.8, rotation=0, color=MUTED, va="bottom")
        ax.set_xlim(0, m["seconds"])
        ax.set_xticks(np.arange(0, m["seconds"], 60), [mmss(t) for t in np.arange(0, m["seconds"], 60)])
        ax.set_title(m["title"], loc="left", fontsize=10.5, weight="bold", color=INK)
    fig.suptitle("Energy: how loud (red) and how busy (blue) the performance is, 6-second window", x=0.01, ha="left",
                 fontsize=13, weight="bold")
    fig.savefig(DOCS / "energy.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def themes(S):
    kinds = [("copy", "#b8432f", "restated (repeat, recapitulation, transposed)"), ("vary", "#7a4ea3", "variation on its harmony"),
             ("opening", "#2f8a5d", "answers it (same first bars)"), ("theme", "#2f5d8a", "develops its motifs")]
    fig, axes = plt.subplots(3, 1, figsize=(17, 10), constrained_layout=True)
    for ax, m in zip(axes, S["movements"]):
        ph = m["phrases"]
        x = {r["name"]: r["seconds"] for r in ph}
        top = 0
        for kind, c, _ in kinds:
            for r in ph:
                src = r[kind]
                if src and src in x:
                    a, b = x[src], r["seconds"]
                    w = abs(b - a)
                    top = max(top, w / 2)
                    ax.add_patch(Arc(((a + b) / 2, 0), w, w * (1 if kind in ("copy", "vary") else -1), theta1=0, theta2=180,
                                     color=c, lw=1.2 if kind in ("copy", "vary") else 0.8, alpha=0.8))
        for r in ph:
            ax.plot(r["seconds"], 0, "o", ms=3.2, color=INK if not r["copy"] else MUTED)
            if not r["copy"]:
                ax.text(r["seconds"], -0.035 * top, r["name"], fontsize=6.2, rotation=90, ha="center", va="top", color=MUTED)
        ax.set(xlim=(-5, m["seconds"] + 5), ylim=(-top * 0.55, top * 0.55), yticks=[])
        ax.spines["left"].set_visible(False)
        ax.set_xticks(np.arange(0, m["seconds"], 60), [mmss(t) for t in np.arange(0, m["seconds"], 60)])
        ax.set_title(f"{m['title']}: arcs above join a phrase to where it comes back; arcs below to what grows out of it",
                     loc="left", fontsize=10.5, weight="bold", color=INK)
    fig.legend(handles=[Patch(fc=c, label=l) for _, c, l in kinds], loc="lower center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, -0.03))
    fig.suptitle("Where the material comes from", x=0.01, ha="left", fontsize=13, weight="bold")
    fig.savefig(DOCS / "themes.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def harmony(S):
    """Chord vocabulary of each movement, by Roman numeral, and the cadences."""
    fig, axes = plt.subplots(1, 3, figsize=(17, 5.2), constrained_layout=True)
    for ax, m in zip(axes, S["movements"]):
        cnt = Counter()
        for on, tonic, mode, root, ctype, bass in m["chords"]:
            nm = T.chord_name((root - tonic) % 12, ctype, (bass - tonic) % 12, mode)
            base = "".join(ch for ch in nm if not ch.isdigit())            # fold inversions together
            cnt[base] += 1
        top = cnt.most_common(14)[::-1]
        tot = sum(cnt.values())
        ax.barh([k for k, _ in top], [100 * v / tot for _, v in top], color="#b8432f", alpha=0.85)
        ax.set_xlabel("% of chords (inversions folded together)")
        cad = Counter(r["cadence"] for r in m["phrases"] if not r["copy"])
        ax.set_title(f"{m['title']}\n{len(m['chords'])} chords; written cadences: "
                     + ", ".join(f"{v} {k}" for k, v in cad.most_common()), loc="left", fontsize=10, weight="bold", color=INK)
    fig.suptitle("Harmony: which chords each movement uses, as Roman numerals in the local key", x=0.01, ha="left",
                 fontsize=13, weight="bold")
    fig.savefig(DOCS / "harmony.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def kn(tonic, mode):
    """Key name with a proper flat sign: Db major -> D♭ major."""
    n = T.key_name(tonic, mode)
    return n[0] + "♭" + n[2:] if n[1] == "b" else n


def guide(S):
    L = [f"# {S['title']}, after the Appassionata", "",
         "*Composed by Claudewig's own models on a Mac; no outside AI service was used. Part of [Project Claudewig](../).*", "",
         f"About **{mmss(S['seconds'])}** in three movements, played on a sampled Yamaha grand "
         "(the Salamander Grand Piano). Movement II runs straight into III without a break. Each movement's player is "
         "below, with its listening guide.", "",
         "The whole sonata as one file, and each movement's MIDI, MusicXML score and piano roll, are in "
         "[output/grand_sonata](https://github.com/guangyic/projectclaudewig/tree/main/output/grand_sonata).", "",
         "## The plan", "",
         "Beethoven's Op. 57 is in F minor. This keeps its architecture and moves it to "
         f"{S['movements'][0]['key']}: every landmark below is the Appassionata's, transposed. "
         "The models choose the harmony and write every note; the plan decides only where the music goes, how long each "
         "phrase is, how busy and how loud it should be, and which earlier phrase it should grow from.", "",
         "| | Appassionata (F minor) | This sonata |", "|---|---|---|",
         "| I | Allegro assai, F minor; theme restated in G♭ (Neapolitan); second theme A♭ major; closing A♭ minor; development from E major; coda with Più allegro | "
         "Allegro assai, C minor; theme restated in D♭; second theme E♭ major; closing E♭ minor; development from B major (C♭); coda with Più allegro |",
         "| II | Andante con moto, D♭ major: theme and variations, ends on a diminished seventh, attacca | "
         "Andante con moto, A♭ major: theme, four variations (the fourth in the minor), theme again, diminished seventh, attacca |",
         "| III | Allegro ma non troppo, F minor; second theme in C minor; development and recapitulation repeated; Presto coda | "
         "Allegro ma non troppo, C minor; second theme in G minor; development and recapitulation repeated; Presto coda |", "",
         "## Diagrams", "",
         "**Form and keys.** Every phrase as a block, coloured by key (warm: home and its relatives; blue: flat side; green: sharp side). Hatched blocks are restated, not newly written.", "",
         "![form](form.png)", "",
         "**The key journey** across all three movements, on the circle of fifths.", "", "![keys](keys.png)", "",
         "**Energy:** loudness and note density of the actual performance.", "", "![energy](energy.png)", "",
         "**Where the material comes from:** repeats, variations, answers and development, as arcs.", "", "![themes](themes.png)", "",
         "**Harmony:** each movement's chord vocabulary.", "", "![harmony](harmony.png)", ""]
    files = {1: "1_allegro", 2: "2_andante", 3: "3_finale"}
    for m in S["movements"]:
        n = m["critic"]["candidates"]
        chosen = ("Only one of three attempts finished (the others stalled on a coda phrase)" if n == 1 else f"The best of {n} complete versions")
        L += [f"## {m['title']} ({kn(m['tonic'], m['mode'])}, {mmss(m['seconds'])})", "",
              f"<audio controls preload=\"none\" src=\"audio/{files[m['number']]}.m4a\"></audio>", "",
              f"{chosen}. Mean critic score {m['critic']['mean']}, weakest phrase {m['critic']['worst']} "
              "(scores run roughly −1 to 1; below 0 means the critic had doubts).", "",
              "### Listening guide", "", "| Time | Bar | Section |", "|---|---|---|"]
        for r in m["phrases"]:
            if r["section"]:
                k = kn(*key_of(m, r))
                sec = r["section"] if k in r["section"] else f"{r['section']} ({k})"
                L.append(f"| {mmss(r['seconds'])} | {r['bar']} | {sec} |")
        L += ["", "<details markdown=\"1\"><summary>Every phrase, with its harmony and critic score (for musicians)</summary>", "",
              "| Bar | Phrase | Key · cadence | Harmony (one bar per ¦) | Comes from | Critic |",
              "|---|---|---|---|---|---|"]
        for r in m["phrases"]:
            src = (f"repeats {r['copy']}" if r["copy"] else f"varies {r['vary']}" if r["vary"] else
                   f"answers {r['opening']}" if r["opening"] else f"develops {r['theme']}" if r["theme"] else "new")
            sc = r["critic"].get("score", "–") if not r["copy"] else "–"
            L.append(f"| {r['bar']} | {r['name']} | {kn(*key_of(m, r))} · {r['cadence']} | "
                     f"{r['harmony'].replace('|', '¦').strip(' ¦')} | {src} | {sc} |")
        L += ["", "</details>", ""]
    L += ["## Honest limits", "",
          "* The form, keys, lengths and dynamics are a plan I wrote from the Appassionata's score. Within each phrase the "
          "harmony planner and note model compose freely, and the critic picks the best of twelve drafts.",
          "* Themes come back exactly (repeats, recapitulation) or as harmony with new notes (variations). What the models "
          "cannot yet do is develop a motif the way Beethoven does, by fragmenting and sequencing it with intent; "
          "\"develops\" here means the earlier phrase is in the model's context, so it tends to borrow its figures.",
          "* One tempo per movement, plus a sudden speed-up for the Più allegro and Presto codas.",
          "* Nobody has yet compared it blind against the real thing. Judge it by ear.", ""]
    (DOCS / "README.md").write_text("\n".join(L))


def main():
    S = json.loads(SRC.read_text())
    DOCS.mkdir(parents=True, exist_ok=True)
    m0 = S["movements"][0]
    home = (m0["tonic"], m0["mode"])
    form_map(S, home)
    key_journey(S, home)
    energy(S)
    themes(S)
    harmony(S)
    guide(S)
    print("wrote", DOCS)


if __name__ == "__main__":
    main()
