"""Load DCML annotated scores (notes, measures, harmonies TSVs) into Score objects.

Times are integer ticks, 24 per quarter note. That represents 32nds and sextuplets
exactly; finer values are rounded.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
import csv
import pickle
from . import theory as T

TPQ = 24
ROOT = Path(__file__).resolve().parent.parent
RAW, CACHE = ROOT / "data/raw", ROOT / "data/cache"
AUTO = "beethoven_auto"             # movements labelled by labeller.py, not by people
BEETHOVEN = ["beethoven_piano_sonatas", AUTO]
PIANO = ["beethoven_piano_sonatas", AUTO, "mozart_piano_sonatas", "kozeluh_sonatas", "jc_bach_sonatas",
         "wf_bach_sonatas", "cpe_bach_keyboard", "scarlatti_sonatas", "bach_en_fr_suites", "handel_keyboard",
         "couperin_clavecin", "chopin_mazurkas", "schumann_kinderszenen", "grieg_lyric_pieces",
         "tchaikovsky_seasons", "dvorak_silhouettes", "liszt_pelerinage", "medtner_tales"]
QUARTETS = ["ABC", "pleyel_quartets", "mendelssohn_quartets"]


@dataclass
class Note:
    on: int
    dur: int
    pitch: int
    hand: int            # 0 = right / upper staff, 1 = left / lower staff


@dataclass
class Chord:
    on: int
    tonic: int           # local key tonic pitch class
    mode: int
    root: int            # absolute pitch classes
    ctype: str
    bass: int
    cadence: str = ""

    @property
    def pcs(self):
        return T.chord_pcs(self.root, self.ctype) | {self.bass}

    @property
    def name(self):
        return T.chord_name((self.root - self.tonic) % 12, self.ctype, (self.bass - self.tonic) % 12, self.mode)


@dataclass
class Bar:
    on: int              # tick at which the (notional, full) bar starts
    length: int
    num: int
    den: int


@dataclass
class Phrase:
    start: int
    end: int
    cadence: str


@dataclass
class Score:
    name: str
    corpus: str
    home: tuple[int, int]
    bars: list[Bar]
    notes: list[Note]
    chords: list[Chord]
    phrases: list[Phrase] = field(default_factory=list)


def _rows(path: Path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def _t(x) -> int:
    return round(Fraction(x) * TPQ)


def read_bars(meas) -> list[Bar]:
    bars: list[Bar] = []
    for m in meas:
        if not m["quarterbeats"]:
            continue                     # first endings: keep the final reading only
        num, den = map(int, m["timesig"].split("/"))
        off = _t(Fraction(m["mc_offset"] or 0) * 4)
        on, act = _t(m["quarterbeats"]), _t(Fraction(m["act_dur"]) * 4)
        if off and bars:                 # second half of a split bar
            bars[-1].length = max(bars[-1].length, on + act - bars[-1].on)
        else:
            bars.append(Bar(on - off, off + act, num, den))
    bars.sort(key=lambda b: b.on)
    return bars



def read_notes(nts) -> list[Note]:
    notes: list[Note] = []
    sounding: dict[tuple, Note] = {}
    rows = [r for r in nts if r["quarterbeats"] and not r.get("gracenote") and r.get("midi")]
    rows.sort(key=lambda r: Fraction(r["quarterbeats"]))
    for r in rows:
        on, dur, p = _t(r["quarterbeats"]), _t(Fraction(r["duration"]) * 4), int(float(r["midi"]))
        key = (r["staff"], p)
        if r["tied"] in ("0", "-1", "0.0", "-1.0"):
            prev = sounding.get(key)
            if prev and abs(prev.on + prev.dur - on) <= 1:
                prev.dur = on + dur - prev.on
                continue
        n = Note(on, max(1, dur), p, 0 if r["staff"] == "1" else 1)
        notes.append(n)
        sounding[key] = n
    best: dict[tuple, Note] = {}
    for n in notes:                      # merge unisons struck by two voices
        k = (n.on, n.pitch)
        if k not in best or n.dur > best[k].dur:
            best[k] = n
    notes = sorted(best.values(), key=lambda n: (n.on, n.pitch))
    return notes


def load_score(corpus: str, name: str) -> Score:
    base = RAW / corpus
    meas = _rows(base / "measures" / f"{name}.measures.tsv")
    harm = _rows(base / "harmonies" / f"{name}.harmonies.tsv")
    nts = _rows(base / "notes" / f"{name}.notes.tsv")

    bars, notes = read_bars(meas), read_notes(nts)

    home = T.parse_note(next(h["globalkey"] for h in harm if h["globalkey"]))
    chords, phrases, start = [], [], None
    last_end = bars[-1].on + bars[-1].length
    cads = [(_t(h["quarterbeats"]), h["cadence"]) for h in harm if h["quarterbeats"] and h.get("cadence")]

    def cadence_near(t):
        """Annotators may put the cadence label a beat or two either side of the bracket."""
        near = [(abs(c - t), name) for c, name in cads if -4 * TPQ <= c - t <= 2 * TPQ]
        return min(near)[1] if near else ""

    for h in harm:
        if not h["quarterbeats"]:
            continue
        on = _t(h["quarterbeats"])
        if h["root"] and h["chord_type"] in T.CHORD_TYPES:
            tonic, mode = T.resolve_key(h["localkey"], home)
            root, bass = (T.fifths_to_pc(int(float(h[c])), tonic) for c in ("root", "bass_note"))
            ctype = h["chord_type"]
            if ctype in ("It", "Ger", "Fr"):      # spell from the flat sixth, whatever the label's root
                tones = [T.fifths_to_pc(int(float(x)), tonic) for x in h["chord_tones"].split(",")]
                fits = [r for r in range(12) if set(tones) <= T.chord_pcs(r, ctype)]
                root = fits[0] if fits else root
            c = Chord(on, tonic, mode, root, ctype, bass, h.get("cadence") or "")
            if chords and chords[-1].on == on:
                chords[-1] = c
            else:
                chords.append(c)
        pe = h.get("phraseend") or ""
        if pe in ("}", "}{", "\\\\") and start is not None:
            phrases.append(Phrase(start, on, cadence_near(on)))
            start = None
        if pe in ("{", "}{", "\\\\"):
            start = on
    if start is not None and start < last_end:
        phrases.append(Phrase(start, last_end, ""))
    return Score(name, corpus, home, bars, notes, chords, phrases)


def load_all(corpora=None, verbose=True) -> list[Score]:
    CACHE.mkdir(parents=True, exist_ok=True)
    out = []
    for c in corpora or PIANO + QUARTETS:
        pk = CACHE / f"{c}.pkl"
        if c == AUTO and not pk.exists():
            continue
        if not pk.exists():
            scores, bad = [], []
            for f in sorted((RAW / c / "harmonies").glob("*.harmonies.tsv")):
                nm = f.name.removesuffix(".harmonies.tsv")
                try:
                    s = load_score(c, nm)
                    if s.notes and s.chords and s.bars:
                        scores.append(s)
                except Exception as e:
                    bad.append((nm, repr(e)))
            pk.write_bytes(pickle.dumps(scores))
            if verbose:
                print(f"{c}: {len(scores)} scores, {len(bad)} failed {bad[:3]}")
        out += pickle.loads(pk.read_bytes())
    return out
