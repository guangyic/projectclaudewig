"""Music theory primitives: Roman numeral keys, chords and note-to-harmony relations.

Conventions follow the DCML annotation standard: keys are Roman numerals relative to
the home key, and chord tones are positions on the line of fifths relative to the
tonic of the *local* key (0 = tonic, 1 = dominant, -3 = minor third, 5 = leading tone).
"""
from __future__ import annotations
import re

MAJOR, MINOR = 0, 1
SCALE = {MAJOR: (0, 2, 4, 5, 7, 9, 11), MINOR: (0, 2, 3, 5, 7, 8, 10)}
NAMES = ["C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
ROMAN = {"i": 0, "ii": 1, "iii": 2, "iv": 3, "v": 4, "vi": 5, "vii": 6}
LETTER = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# chord type -> semitones above the root
CHORD_TYPES = {
    "M": (0, 4, 7), "m": (0, 3, 7), "o": (0, 3, 6), "+": (0, 4, 8),
    "Mm7": (0, 4, 7, 10), "MM7": (0, 4, 7, 11), "mm7": (0, 3, 7, 10),
    "o7": (0, 3, 6, 9), "%7": (0, 3, 6, 10), "+7": (0, 4, 8, 10),
    "mM7": (0, 3, 7, 11), "+M7": (0, 4, 8, 11),
    # augmented sixths, measured from the note a semitone above the dominant
    "It": (0, 4, 10), "Ger": (0, 4, 7, 10), "Fr": (0, 4, 6, 10),
}


def parse_note(name: str) -> tuple[int, int]:
    """'f#' -> (6, MINOR); case gives the mode."""
    pc = LETTER[name[0].upper()] + name.count("#") - name[1:].count("b")
    return pc % 12, MINOR if name[0].islower() else MAJOR


def resolve_key(numeral: str, home: tuple[int, int]) -> tuple[int, int]:
    """Resolve a key such as 'vi/V' against a (tonic, mode) home key."""
    tonic, mode = home
    for part in reversed(numeral.split("/")):
        m = re.fullmatch(r"([b#]*)([ivIV]+)", part)
        if not m:
            raise ValueError(f"bad key numeral {numeral!r}")
        acc, deg = m.groups()
        tonic = (tonic + SCALE[mode][ROMAN[deg.lower()]] + acc.count("#") - acc.count("b")) % 12
        mode = MINOR if deg.islower() else MAJOR
    return tonic, mode


def fifths_to_pc(f: int, tonic: int) -> int:
    return (tonic + 7 * f) % 12


def chord_pcs(root: int, ctype: str) -> frozenset[int]:
    return frozenset((root + i) % 12 for i in CHORD_TYPES[ctype])


def scale_pcs(tonic: int, mode: int) -> frozenset[int]:
    """Scale membership. Minor admits the raised 6th and 7th of the melodic form."""
    pcs = {(tonic + i) % 12 for i in SCALE[mode]}
    if mode == MINOR:
        pcs |= {(tonic + 9) % 12, (tonic + 11) % 12}
    return frozenset(pcs)


_DEG = {0: "I", 1: "bII", 2: "II", 3: "bIII", 4: "III", 5: "IV", 6: "#IV",
        7: "V", 8: "bVI", 9: "VI", 10: "bVII", 11: "VII"}
_DEG_MIN = {**_DEG, 3: "III", 4: "#III", 8: "VI", 9: "#VI", 10: "VII", 11: "#VII"}


def chord_name(root_rel: int, ctype: str, bass_rel: int, mode: int) -> str:
    """Readable Roman numeral for a chord given relative to the local tonic."""
    if ctype in ("It", "Ger", "Fr"):
        return ctype + "6"
    deg = (_DEG_MIN if mode == MINOR else _DEG)[root_rel % 12]
    if ctype in ("o", "o7", "%7") and root_rel % 12 == 11:
        deg = "VII"
    tones = CHORD_TYPES[ctype]
    if tones[1] == 3:
        deg = deg.lower()
    mark = {"o": "o", "o7": "o", "%7": "%", "+": "+", "+7": "+", "+M7": "+", "MM7": "M", "mM7": "M"}.get(ctype, "")
    iv = (bass_rel - root_rel) % 12
    inv = tones.index(iv) if iv in tones else 0
    fig = ("7", "65", "43", "2")[inv] if len(tones) == 4 else ("", "6", "64")[inv]
    return deg + mark + fig


def key_name(tonic: int, mode: int) -> str:
    return NAMES[tonic % 12] + (" minor" if mode == MINOR else " major")
