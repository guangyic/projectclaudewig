"""Write a composition as performance MIDI, annotated MusicXML and a piano-roll picture."""
from __future__ import annotations
import bisect
import mido
import numpy as np
from . import theory as T
from .corpus import Score, TPQ

FIFTHS = {0: 0, 7: 1, 2: 2, 9: 3, 4: 4, 11: 5, 6: 6, 1: -5, 8: -4, 3: -3, 10: -2, 5: -1}


def tonic_fifths(tonic, mode):
    """Position of the tonic on the line of fifths, choosing the simpler key signature."""
    f = FIFTHS[tonic]
    if mode == T.MINOR and f < -2:
        f += 12                               # G# minor rather than Ab minor, C# rather than Db
    return f


def spell(pitch, tonic, mode):
    """Name a MIDI pitch as the local key would: in F minor 68 is Ab, never G#."""
    t = tonic_fifths(tonic, mode)
    lo = t - 5 if mode == T.MINOR else t - 4
    f = next(f for f in range(lo, lo + 12) if (f * 7) % 12 == pitch % 12)
    letter, acc = "FCGDAEB"[(f + 1) % 7], (f + 1) // 7
    name = letter + ("#" * acc if acc > 0 else "-" * -acc)
    octave = (pitch - acc - T.LETTER[letter]) // 12 - 1
    return f"{name}{octave}"


def write_midi(notes, pedal, path):
    m, tr = mido.MidiFile(ticks_per_beat=480), mido.MidiTrack()
    m.tracks.append(tr)
    tr += [mido.MetaMessage("set_tempo", tempo=500000), mido.Message("program_change", program=0)]
    ev = [(a, 2, mido.Message("note_on", note=p, velocity=v)) for a, _, p, v in notes]
    ev += [(b, 1, mido.Message("note_off", note=p)) for _, b, p, _ in notes]
    ev += [(t, 0, mido.Message("control_change", control=64, value=int(v))) for t, v in pedal]
    last = 0
    for t, _, msg in sorted(ev, key=lambda e: e[:2]):
        k = round(t * 960)
        tr.append(msg.copy(time=max(0, k - last)))
        last = max(last, k)
    m.save(path)


def write_musicxml(s: Score, path, title, sections=(), bpm=120):
    from music21 import clef, expressions, key, layout, meter, metadata, note, chord, stream, tempo
    sc = stream.Score()
    sc.insert(0, metadata.Metadata(title=title, composer="Project Claudewig"))
    bar, co = s.bars[0], [c.on for c in s.chords]
    sig = tonic_fifths(*s.home) - (3 if s.home[1] == T.MINOR else 0)
    parts = []
    for h in (0, 1):
        p = stream.PartStaff(id=("RH", "LH")[h])
        p.append([clef.TrebleClef() if h == 0 else clef.BassClef(), key.KeySignature(sig), meter.TimeSignature(f"{bar.num}/{bar.den}")])
        by = {}
        for n in s.notes:
            if n.hand == h:
                by.setdefault(n.on, []).append(n)
        ons = sorted(by)
        end = s.bars[-1].on + s.bars[-1].length
        for on, nx in zip(ons, ons[1:] + [end]):
            b = s.bars[bisect.bisect_right([b.on for b in s.bars], on) - 1]
            d = min(max(n.dur for n in by[on]), nx - on, b.on + b.length - on)
            c = s.chords[max(0, bisect.bisect_right(co, on) - 1)]
            names = sorted({spell(n.pitch, c.tonic, c.mode) for n in by[on]})
            e = chord.Chord(names) if len(names) > 1 else note.Note(names[0])
            e.quarterLength = d / TPQ
            p.insert(on / TPQ, e)
        parts.append(p)
    parts[0].insert(0, tempo.MetronomeMark(number=round(bpm)))
    for t, name in sections:
        x = expressions.TextExpression(name)
        x.placement = "above"
        x.style.fontWeight = "bold"
        parts[0].insert(t / TPQ, x)
    prev = (s.home)
    for c in s.chords:
        lab = c.name
        if (c.tonic, c.mode) != prev:
            lab = f"{T.key_name(c.tonic, c.mode)}: {lab}"
            prev = (c.tonic, c.mode)
        x = expressions.TextExpression(lab)
        x.placement = "below"
        parts[1].insert(c.on / TPQ, x)
    for p in parts:
        sc.insert(0, p)
    sc.insert(0, layout.StaffGroup(parts, symbol="brace", barTogether=True))
    sc.write("musicxml", fp=str(path), makeNotation=True)


def piano_roll(s: Score, path, title, sections=(), bars=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    B = s.bars[: bars or len(s.bars)]
    end, L = B[-1].on + B[-1].length, B[0].length
    rows = max(1, int(np.ceil(len(B) / 16)))
    fig, ax = plt.subplots(rows, 1, figsize=(16, 2.9 * rows), squeeze=False, constrained_layout=True)
    ps = [n.pitch for n in s.notes if n.on < end]
    for r, a in enumerate(ax[:, 0]):
        x0, x1 = r * 16 * L, (r + 1) * 16 * L
        a.set(xlim=(x0, x1), ylim=(min(ps) - 9, max(ps) + 4))
        for b in B:
            if x0 <= b.on < x1:
                a.axvline(b.on, color="#e3e1dc", lw=.8, zorder=0)
        for n in s.notes:
            if x0 <= n.on < x1:
                a.barh(n.pitch, max(1, n.dur - 1), left=n.on, height=.9, color=("#c2552d", "#2f5d8a")[n.hand])
        for p in s.phrases:
            if x0 <= p.start < x1 and p.start:
                a.axvline(p.start, color="#555", lw=1.1, ls=":")
        for c in s.chords:
            if x0 <= c.on < x1:
                a.text(c.on + 2, min(ps) - 7 + 3 * ([d.on for d in s.chords].index(c.on) % 2), c.name, fontsize=6.5, color="#333")
        for t, nm in sections:
            if x0 <= t < x1:
                a.text(t + 3, max(ps) + 1.2, nm, fontsize=9, weight="bold")
        a.set_yticks([p for p in range(24, 100, 12)], [f"C{p // 12 - 1}" for p in range(24, 100, 12)], fontsize=8)
        a.set_xticks([b.on for b in B if x0 <= b.on < x1][::4], [i + 1 for i, b in enumerate(B) if x0 <= b.on < x1][::4], fontsize=8)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
    fig.suptitle(title + "   (orange: right hand, blue: left hand, dotted: phrase boundaries)", fontsize=11, x=0.01, ha="left")
    fig.savefig(path, dpi=110)
    plt.close(fig)
