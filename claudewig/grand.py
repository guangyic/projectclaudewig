"""A full three-movement sonata on the plan of Beethoven's Appassionata (Op. 57), moved to any minor key.

Each function returns the phrase plan of one movement; keys are (semitones above the movement's home, mode),
with mode 0 major and 1 minor, as in compose.py. The Appassionata's own landmarks, transposed from F minor:

I   Allegro assai. A hushed theme in the tonic, at once restated a semitone higher (the Neapolitan), broken
    by fortissimo outbursts. Second theme in the relative major, built from the first theme's rhythm; closing
    theme in the relative major's minor. The development starts a semitone below (C flat = B major), and the
    second theme returns in the submediant. A long coda, with a Più allegro, that dies away pianissimo.
II  Andante con moto in the submediant: a hymn-like theme, variations that move faster each time, the theme
    again, and a diminished seventh that runs straight into the finale.
III Allegro ma non troppo: perpetual motion; the second theme in the minor dominant; the development and
    recapitulation repeated, as Beethoven marks it; a Presto coda on a new stamping tune.
"""
from __future__ import annotations
from .compose import FORMS, Spec

MAJ, MIN = 0, 1


def again(specs, label, rename="'"):
    """Play a run of phrases again exactly (a repeat sign). Copies of copies are fine."""
    out = []
    for i, s in enumerate(specs):
        out.append(Spec(s.name + rename, s.bars, s.key, s.cad, copy=s.name, dyn=s.dyn, tempo=s.tempo,
                        section=label if i == 0 else ""))
    return out


def allegro(mode=MIN, d=1.0):
    h, N, R, r = (0, MIN), (1, MAJ), (3, MAJ), (3, MIN)
    expo = [
        Spec("P1", 4, h, "HC", busy=2.0, dyn=(-18, -14), section="Exposition: the first theme, pianissimo"),
        Spec("P2", 4, N, "HC", copy="P1", shift=1, dyn=(-16, -12), section="The same theme a semitone higher (Neapolitan)"),
        Spec("P3", 4, h, "HC", busy=2.6, dyn=(-14, -8), theme="P1"),
        Spec("P4", 4, h, "PAC", busy=6.5, dyn=(12, 16), theme="P1", section="Outburst, fortissimo"),
        Spec("P5", 4, h, "HC", busy=2.4, dyn=(-14, -8), opening="P1"),
        Spec("P6", 4, h, "HC", busy=7.0, dyn=(12, 16), theme="P4"),
        Spec("TR1", 8, h, "HC", to=R, busy=5.0, dyn=(8, 0), theme="P1", section="Transition"),
        Spec("TR2", 4, R, "HC", busy=3.0, dyn=(0, -10), tonic_start=False),
        Spec("S1", 4, R, "HC", busy=3.0 * d, dyn=(-10, -6), theme="P1", section="Second theme, relative major, from the first theme's rhythm"),
        Spec("S2", 4, R, "PAC", busy=3.4 * d, dyn=(-8, -2), opening="S1"),
        Spec("S3", 8, R, "HC", busy=5.5 * d, dyn=(0, 10), theme="S1"),
        Spec("S4", 4, R, "PAC", busy=4.0 * d, dyn=(4, 8), opening="S1"),
        Spec("CL1", 8, r, "PAC", busy=6.0 * d, dyn=(10, 14), section="Closing theme in the relative major's minor"),
        Spec("CL2", 8, r, "PAC", busy=6.5 * d, dyn=(14, 10), opening="CL1"),
        Spec("CL3", 4, r, "PAC", busy=3.0, dyn=(0, -12), theme="P1"),
    ]
    dev = [
        Spec("D1", 4, (11, MAJ), "HC", copy="P1", shift=-1, dyn=(-14, -10), section="Development: the first theme in C flat (B major)"),
        Spec("D2", 8, (11, MAJ), "HC", to=(4, MIN), busy=4.5, dyn=(-6, 6), theme="P1", tonic_start=False),
        Spec("D2b", 8, (4, MIN), "HC", busy=5.0, dyn=(0, 8), theme="S1"),
        Spec("D3", 8, (4, MIN), "HC", to=(0, MAJ), busy=5.5, dyn=(4, 12), theme="P4", tonic_start=False),
        Spec("D4", 8, (0, MAJ), "HC", to=(8, MAJ), busy=5.0, dyn=(8, 0), theme="TR1", tonic_start=False),
        Spec("D5", 4, (8, MAJ), "HC", copy="S1", shift=5, dyn=(-10, -6), section="The second theme in the submediant"),
        Spec("D6", 4, (8, MAJ), "HC", to=(5, MIN), busy=3.6, dyn=(-6, 0), opening="D5"),
        Spec("D7", 8, (5, MIN), "HC", to=h, busy=6.0, dyn=(6, 16), theme="P4", tonic_start=False),
        Spec("D7b", 8, h, "HC", busy=7.0, dyn=(12, 16), theme="P1", tonic_start=False),
        Spec("D8", 8, h, "HC", busy=6.5, dyn=(16, 16), theme="P3", tonic_start=False, section="Retransition: hammering the dominant"),
        Spec("D9", 4, h, "HC", busy=4.0, dyn=(16, 10), theme="P1", tonic_start=False),
    ]
    recap = [
        Spec("R1", 4, h, copy="P1", dyn=(8, 12), section="Recapitulation, now agitated"),
        Spec("R2", 4, N, copy="P2", dyn=(8, 12)),
        Spec("R3", 4, h, copy="P3", dyn=(-6, 0)),
        Spec("R4", 4, h, copy="P4", dyn=(14, 16)),
        Spec("RT", 8, h, "HC", to=(0, MAJ), busy=5.0, dyn=(8, -6), theme="TR1", section="Transition, turning to the tonic major"),
        Spec("RS1", 4, (0, MAJ), copy="S1", shift=-3, dyn=(-10, -6), section="Second theme in the tonic major"),
        Spec("RS2", 4, (0, MAJ), copy="S2", shift=-3, dyn=(-8, -2)),
        Spec("RS3", 8, (0, MAJ), copy="S3", shift=-3, dyn=(0, 10)),
        Spec("RS4", 4, (0, MAJ), copy="S4", shift=-3, dyn=(4, 8)),
        Spec("RC1", 8, h, copy="CL1", shift=-3, dyn=(10, 14), section="Closing theme in the tonic minor"),
        Spec("RC2", 8, h, copy="CL2", shift=-3, dyn=(14, 10)),
    ]
    coda = [
        Spec("C1", 4, N, copy="P1", shift=1, dyn=(-8, -2), section="Coda: the theme in the Neapolitan again"),
        Spec("C2", 8, N, "HC", to=h, busy=5.0, dyn=(0, 12), theme="P1", tonic_start=False),
        Spec("C3", 8, h, "HC", busy=6.5, dyn=(10, 16), theme="S1"),
        Spec("C3b", 8, h, "HC", busy=4.0, dyn=(0, -10), theme="P1", tonic_start=False),
        Spec("C4", 8, h, "PAC", busy=7.5, dyn=(14, 16), theme="P4", tempo=1.15, section="Più allegro"),
        Spec("C5", 8, h, "PAC", busy=7.5, dyn=(16, 10), opening="C4", tempo=1.15),
        Spec("C6", 4, h, "PAC", busy=2.4, dyn=(-10, -20), theme="P1", tempo=1.15, section="Dying away"),
    ]
    return expo + again(expo, "Exposition repeated") + dev + recap + coda


def andante(mode=MAJ, d=1.0):
    h, m = (0, MAJ), (0, MIN)

    def var(tag, busy, dyn, label, key=h, repeat=True):
        a = Spec(f"{tag}a", 8, key, "HC", vary="T1", busy=busy, dyn=dyn, section=label)
        b = Spec(f"{tag}b", 8, key, "PAC", vary="T2", busy=busy, dyn=dyn)
        if not repeat:                           # written-out repeats, varied again
            return [a, Spec(f"{tag}a2", 8, key, "HC", vary="T1", busy=busy * 1.1, dyn=dyn),
                    b, Spec(f"{tag}b2", 8, key, "PAC", vary="T2", busy=busy * 1.1, dyn=(dyn[0], dyn[1] + 4))]
        return [a, Spec(a.name + "'", 8, key, copy=a.name, dyn=dyn), b, Spec(b.name + "'", 8, key, copy=b.name, dyn=dyn)]

    return [
        Spec("T1", 8, h, "HC", busy=1.6, dyn=(-14, -12), section="Theme: Andante con moto, a hymn in the submediant"),
        Spec("T1'", 8, h, copy="T1", dyn=(-14, -12)),
        Spec("T2", 8, h, "PAC", busy=1.8, dyn=(-12, -14), theme="T1"),
        Spec("T2'", 8, h, copy="T2", dyn=(-12, -14)),
        *var("V1", 3.0, (-12, -8), "Variation 1: the theme in syncopated eighths"),
        *var("V2", 4.8, (-10, -4), "Variation 2: sixteenths"),
        *var("V3", 7.5, (-6, 2), "Variation 3: thirty-seconds", repeat=False),
        *var("V4", 3.6, (-12, -8), "Variation 4: minore", key=m),
        Spec("TR1", 8, h, copy="T1", dyn=(-12, -12), section="The theme returns"),
        Spec("TR2", 8, h, copy="T2", dyn=(-12, -16)),
        Spec("END", 4, h, "PAC", busy=1.4, dyn=(-14, -20), theme="T1", section="Breaks off on a diminished seventh: attacca"),
    ]


def finale(mode=MIN, d=1.0):
    h, v, iv, VI = (0, MIN), (7, MIN), (5, MIN), (8, MAJ)
    expo = [
        Spec("IN1", 4, h, "HC", busy=2.0, dyn=(14, 16), section="Introduction: hammered chords"),
        Spec("IN2", 4, h, "HC", busy=5.5, dyn=(12, -6), theme="IN1", tonic_start=False),
        Spec("P1", 8, h, "HC", busy=6.0, dyn=(-10, -4), section="First theme: perpetual motion"),
        Spec("P2", 8, h, "PAC", busy=6.0, dyn=(-4, 4), opening="P1"),
        Spec("P3", 8, h, "HC", busy=6.5, dyn=(4, 10), theme="P1"),
        Spec("P4", 8, h, "PAC", busy=6.5, dyn=(10, 4), opening="P3"),
        Spec("TR", 8, h, "HC", to=v, busy=6.5, dyn=(6, 12), theme="P1", section="Transition"),
        Spec("S1", 8, v, "HC", busy=5.5, dyn=(-6, 0), section="Second theme, in the minor dominant"),
        Spec("S2", 8, v, "PAC", busy=6.0, dyn=(0, 8), opening="S1"),
        Spec("S3", 8, v, "HC", busy=6.5, dyn=(6, 12), theme="S1"),
        Spec("CL1", 8, v, "PAC", busy=7.0, dyn=(10, 14), theme="P1", section="Closing"),
        Spec("CL2", 8, v, "PAC", busy=4.0, dyn=(10, -4), theme="IN1"),
    ]
    dev = [
        Spec("D1", 8, iv, "HC", busy=4.0, dyn=(-8, -2), section="Development: a new theme in the subdominant"),
        Spec("D2", 8, iv, "PAC", busy=4.5, dyn=(-4, 4), opening="D1"),
        Spec("D3", 8, iv, "HC", to=VI, busy=6.0, dyn=(2, 10), theme="P1", tonic_start=False),
        Spec("D4", 8, VI, "HC", busy=6.0, dyn=(6, 12), theme="D1"),
        Spec("D5", 8, VI, "HC", to=iv, busy=6.0, dyn=(8, 12), theme="P1", tonic_start=False),
        Spec("D6", 8, iv, "HC", to=h, busy=6.5, dyn=(8, 14), theme="P1", tonic_start=False),
        Spec("D7", 8, h, "HC", busy=6.0, dyn=(14, 6), tonic_start=False, section="Retransition over the dominant"),
        Spec("D8", 8, h, "HC", busy=3.0, dyn=(0, -10), theme="IN2", tonic_start=False),
    ]
    recap = [
        Spec("R1", 8, h, copy="P1", dyn=(-10, -4), section="Recapitulation"),
        Spec("R2", 8, h, copy="P2", dyn=(-4, 4)),
        Spec("R3", 8, h, copy="P3", dyn=(4, 10)),
        Spec("RT", 8, h, "HC", busy=6.5, dyn=(6, 12), theme="TR", section="Transition, staying home"),
        Spec("RS1", 8, h, copy="S1", shift=5, dyn=(-6, 0), section="Second theme in the tonic"),
        Spec("RS2", 8, h, copy="S2", shift=5, dyn=(0, 8)),
        Spec("RS3", 8, h, copy="S3", shift=5, dyn=(6, 12)),
        Spec("RC1", 8, h, copy="CL1", shift=5, dyn=(10, 14)),
        Spec("RC2", 8, h, copy="CL2", shift=5, dyn=(10, -4)),
    ]
    coda = [
        Spec("Q1", 8, h, "HC", busy=4.0, dyn=(14, 16), tempo=1.3, section="Coda: Presto, a new stamping tune"),
        Spec("Q2", 8, h, "PAC", busy=4.5, dyn=(14, 16), opening="Q1", tempo=1.3),
        Spec("Q1'", 8, h, copy="Q1", dyn=(14, 16), tempo=1.3),
        Spec("Q2'", 8, h, copy="Q2", dyn=(14, 16), tempo=1.3),
        Spec("Q3", 8, h, "HC", busy=7.0, dyn=(12, 16), theme="P1", tempo=1.3),
        Spec("Q4", 8, h, "PAC", busy=7.5, dyn=(16, 16), theme="Q1", tempo=1.3),
        Spec("Q5", 8, h, "PAC", busy=7.5, dyn=(16, 16), opening="Q4", tempo=1.3, section="Final cadences"),
    ]
    return expo + dev + recap + again(dev + recap, "Development and recapitulation repeated") + coda


# (form, meter, quarter-note bpm, key of the movement relative to the sonata's tonic, title)
SONATA = [
    ("grand_allegro", "4/4", 138, (0, MIN), "I. Allegro assai"),
    ("grand_andante", "2/4", 46, (8, MAJ), "II. Andante con moto"),
    ("grand_finale", "2/4", 112, (0, MIN), "III. Allegro ma non troppo – Presto"),
]
FORMS.update({"grand_allegro": (allegro, "4/4", 138), "grand_andante": (andante, "2/4", 46),
              "grand_finale": (finale, "2/4", 112)})


def check():
    """Every copy, opening, theme and variation must point back to an earlier phrase."""
    from .compose import seconds
    for f, meter, bpm, _, title in SONATA:
        specs = FORMS[f][0]()
        seen = set()
        for s in specs:
            for ref in (s.copy, s.opening, s.theme, s.vary):
                assert ref is None or ref in seen, (f, s.name, ref)
            assert s.name not in seen, (f, s.name)
            seen.add(s.name)
        wrote = sum(s.bars for s in specs if not s.copy)
        print(f"{title:38s} {sum(s.bars for s in specs):4d} bars ({wrote} written)  ~{seconds(f, meter, bpm) / 60:.1f} min")


if __name__ == "__main__":
    check()
