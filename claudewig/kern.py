"""Read Humdrum **kern scores (Craig Sapp's edition of the 32 sonatas) into Score objects without harmony."""
from __future__ import annotations
from fractions import Fraction
import warnings
from .corpus import RAW, TPQ, Bar, Note, Score

KERN = RAW / "kern/bps/kern"


def _t(x) -> int:
    return round(Fraction(x).limit_denominator(96) * TPQ)


def load_kern(name: str) -> Score:
    """name like '22-1'. Repeats are not unfolded; ties are merged; grace notes dropped."""
    from music21 import converter, meter, note, chord
    warnings.filterwarnings("ignore")
    no, mv = name.split("-")
    sc = converter.parse(str(KERN / f"sonata{int(no):02d}-{mv}.krn"))
    parts = list(sc.parts)
    avg = []
    for p in parts:
        ps = [x.pitch.midi for x in p.recurse().notes if isinstance(x, note.Note)]
        avg.append(sum(ps) / max(1, len(ps)))
    order = sorted(range(len(parts)), key=lambda i: -avg[i])     # highest staff = right hand
    bars, seen = [], set()
    first = next(iter(parts[order[0]].recurse().getElementsByClass(meter.TimeSignature)), None)
    for m in parts[order[0]].getElementsByClass("Measure"):
        own = list(m.recurse().getElementsByClass(meter.TimeSignature))
        ts = own[0] if own else m.getContextByClass(meter.TimeSignature) or first
        num, den = (ts.numerator, ts.denominator) if ts else (4, 4)
        full = _t(Fraction(num * 4, den))
        on, act = _t(m.offset), _t(m.duration.quarterLength)
        if on in seen:
            continue
        seen.add(on)
        bars.append(Bar(on + act - full if act < full and not bars else on, max(act, 1) if bars else full, num, den))
    notes = []
    for hand, i in enumerate(order[:2]):
        p = parts[i].stripTies()
        for x in p.flatten().notes:
            if x.duration.isGrace or x.duration.quarterLength == 0:
                continue
            on, dur = _t(x.offset), max(1, _t(x.duration.quarterLength))
            for pt in (x.pitches if isinstance(x, chord.Chord) else [x.pitch]):
                notes.append(Note(on, dur, pt.midi, hand))
    best = {}
    for n in notes:
        k = (n.on, n.pitch)
        if k not in best or n.dur > best[k].dur:
            best[k] = n
    notes = sorted(best.values(), key=lambda n: (n.on, n.pitch))
    shift = -min(b.on for b in bars)
    for b in bars:
        b.on += shift
    for n in notes:
        n.on += shift
    return Score(name, "beethoven_auto", (0, 0), bars, notes, [], [])
