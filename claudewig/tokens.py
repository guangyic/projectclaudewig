"""Harmony-conditioned token language for piano scores.

Each bar:   BAR METER PH_k CAD_x RR_i LR_j   then events in time order:
  POS_p     tick within the bar
  KEY ROOT TYPE BASS      whenever the harmony changes (always before the notes there)
  PITCH_h DUR             per note, left hand first, bottom to top
PH_k is the number of bars left until the phrase's cadence and CAD_x names that cadence,
so the model always knows where the phrase is heading. RR and LR say how busy each hand is
(attacks per quarter note), which controls texture without dictating any notes.
"""
from __future__ import annotations
import bisect
import numpy as np
from . import theory as T
from .corpus import Score, TPQ, Bar, Chord, Note

METERS = ["2/4", "3/4", "4/4", "2/2", "6/8", "3/8", "9/8", "12/8", "3/2", "other"]
CADS = ["none", "PAC", "IAC", "HC", "DC", "EC", "PC"]
CTYPES = list(T.CHORD_TYPES)
DURS = [1, 2, 3, 4, 5, 6, 8, 9, 10, 12, 15, 16, 18, 20, 21, 24, 30, 32, 36, 42, 48, 54, 60, 72, 84, 96, 108, 120, 144, 192]
MAXPOS, PLO, PHI, NPH = 192, 21, 108, 10
RATES = [0, .25, .5, 1, 1.5, 2, 3, 4, 6, 8]       # attacks per quarter note

VOCAB: list[str] = ["PAD", "BOS", "EOS", "BAR"]
STYLES = ("beethoven_early", "beethoven_middle", "beethoven_late", "classical", "baroque", "romantic", "quartet")
VOCAB += [f"COMP_{c}" for c in STYLES]
VOCAB += [f"METER_{m}" for m in METERS] + [f"PH_{i}" for i in range(NPH)] + [f"CAD_{c}" for c in CADS]
VOCAB += [f"{h}R_{i}" for h in "RL" for i in range(len(RATES))] + [f"POS_{i}" for i in range(MAXPOS)]
VOCAB += [f"KEY_{t}_{m}" for m in (0, 1) for t in range(12)] + [f"ROOT_{i}" for i in range(12)]
VOCAB += [f"TYPE_{c}" for c in CTYPES] + [f"BASS_{i}" for i in range(12)]
VOCAB += [f"PITCH_{h}_{p}" for h in (0, 1) for p in range(PLO, PHI + 1)] + [f"DUR_{d}" for d in DURS]
ID = {t: i for i, t in enumerate(VOCAB)}
V = len(VOCAB)
KIND = [t.split("_")[0] for t in VOCAB]


def shift_map(k: int) -> np.ndarray:
    """Token permutation that transposes by k semitones (out-of-range pitches fold by octave)."""
    m = np.arange(V)
    for i, t in enumerate(VOCAB):
        f = t.split("_")
        if f[0] == "KEY":
            m[i] = ID[f"KEY_{(int(f[1]) + k) % 12}_{f[2]}"]
        elif f[0] in ("ROOT", "BASS"):
            m[i] = ID[f"{f[0]}_{(int(f[1]) + k) % 12}"]
        elif f[0] == "PITCH":
            p = int(f[2]) + k
            p = p + 12 if p < PLO else p - 12 if p > PHI else p
            m[i] = ID[f"PITCH_{f[1]}_{p}"]
    return m


PERIODS = {"early": range(1, 16), "middle": range(16, 28), "late": range(28, 33)}


def period_of(name: str) -> str:
    """Sonata number -> period: early to Op. 28 (1802), middle Op. 31 to Op. 90, late Op. 101 to 111."""
    no = int(name.split("-")[0])
    return next(p for p, r in PERIODS.items() if no in r)


def style_of(corpus: str, name: str = "") -> str:
    if corpus.startswith("beethoven"):
        return f"beethoven_{period_of(name)}"
    if corpus in ("ABC", "pleyel_quartets", "mendelssohn_quartets"):
        return "quartet"
    if corpus in ("mozart_piano_sonatas", "kozeluh_sonatas", "jc_bach_sonatas"):
        return "classical"
    if corpus in ("wf_bach_sonatas", "cpe_bach_keyboard", "scarlatti_sonatas", "bach_en_fr_suites",
                  "handel_keyboard", "couperin_clavecin"):
        return "baroque"
    return "romantic"


def snap_dur(d: int) -> int:
    return min(DURS, key=lambda x: (abs(x - d), x))


def rate_bucket(attacks: int, length: int) -> int:
    r = attacks / max(1, length) * TPQ
    return 0 if not attacks else min(range(1, len(RATES)), key=lambda i: abs(np.log(RATES[i] / r)))


def hand_rates(notes, length) -> tuple[int, int]:
    """(right, left) activity buckets for the notes of one bar."""
    return tuple(rate_bucket(len({n.on for n in notes if n.hand == h}), length) for h in (0, 1))


def meter_token(num, den):
    m = f"{num}/{den}"
    return ID[f"METER_{m if m in METERS else 'other'}"]


def bar_header(bar: Bar, ph: int, cad: str, rates: tuple[int, int]) -> list[int]:
    return [ID["BAR"], meter_token(bar.num, bar.den), ID[f"PH_{min(max(ph, 0), NPH - 1)}"],
            ID[f"CAD_{cad or 'none'}"], ID[f"RR_{rates[0]}"], ID[f"LR_{rates[1]}"]]


def chord_tokens(c: Chord) -> list[int]:
    return [ID[f"KEY_{c.tonic}_{c.mode}"], ID[f"ROOT_{c.root}"], ID[f"TYPE_{c.ctype}"], ID[f"BASS_{c.bass}"]]


def note_tokens(n: Note) -> list[int]:
    return [ID[f"PITCH_{n.hand}_{n.pitch}"], ID[f"DUR_{snap_dur(n.dur)}"]]


def encode(s: Score) -> tuple[list[int], list[int]]:
    """Return (tokens, index of every BAR token)."""
    starts = [b.on for b in s.bars]
    bar_of = lambda t: max(0, bisect.bisect_right(starts, t) - 1)
    nb = len(s.bars)
    ph, cad = [NPH - 1] * nb, ["none"] * nb
    for p in s.phrases:
        a, z = bar_of(p.start), bar_of(p.end)
        for b in range(a, min(z, nb - 1) + 1):
            if b == a and b < z and p.start > s.bars[b].on + s.bars[b].length // 2:
                continue                              # upbeat bar belongs to the previous phrase
            ph[b], cad[b] = z - b, p.cadence or "none"
    by_bar: list[dict] = [{} for _ in range(nb)]
    in_bar = [[] for _ in range(nb)]
    for c in s.chords:
        b = bar_of(c.on)
        by_bar[b].setdefault(c.on - starts[b], [None, []])[0] = c
    for n in s.notes:
        if PLO <= n.pitch <= PHI:
            b = bar_of(n.on)
            by_bar[b].setdefault(n.on - starts[b], [None, []])[1].append(n)
            in_bar[b].append(n)
    toks, idx = [ID["BOS"], ID[f"COMP_{style_of(s.corpus, s.name)}"]], []
    for b, bar in enumerate(s.bars):
        idx.append(len(toks))
        toks += bar_header(bar, ph[b], cad[b], hand_rates(in_bar[b], bar.length))
        for pos in sorted(by_bar[b]):
            if not 0 <= pos < MAXPOS:
                continue
            c, ns = by_bar[b][pos]
            toks.append(ID[f"POS_{pos}"])
            if c:
                toks += chord_tokens(c)
            for n in sorted(ns, key=lambda n: (-n.hand, n.pitch)):
                toks += note_tokens(n)
    return toks + [ID["EOS"]], idx
BAR_ID = ID["BAR"]
