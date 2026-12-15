import copy
import numpy as np
from claudewig import theory as T
from claudewig.compose import FORMS, MAX_SECONDS, MOVEMENTS, PhraseOut, Spec, dump_state, load_state, release, seconds, transpose_phrase
from claudewig.corpus import Bar, Chord, Note, Phrase, Score
from claudewig.export import spell
from claudewig.planner import PlanChord, Planner
from claudewig.tokens import ID, PHI, PLO, V, VOCAB, encode, period_of, shift_map, style_of


def test_keys():
    f_minor = T.parse_note("f")
    assert f_minor == (5, T.MINOR)
    assert T.resolve_key("III", f_minor) == (8, T.MAJOR)          # A flat major
    assert T.resolve_key("V/III", f_minor) == (3, T.MAJOR)        # E flat major
    assert T.resolve_key("vi/V", T.parse_note("C")) == (4, T.MINOR)
    assert T.resolve_key("#iii", T.parse_note("E")) == (9, T.MINOR)


def test_roman_numerals():
    assert T.chord_name(7, "Mm7", 11, T.MINOR) == "V65"
    assert T.chord_name(2, "o", 5, T.MINOR) == "iio6"
    assert T.chord_name(11, "o7", 5, T.MINOR) == "viio43"
    assert T.chord_name(0, "M", 7, T.MAJOR) == "I64"


def test_spelling_follows_the_key():
    assert spell(68, 5, T.MINOR) == "A-4"                          # F minor: A flat
    assert spell(64, 5, T.MINOR) == "E4"                           # its leading tone is E natural
    assert spell(66, 7, T.MAJOR) == "F#4"
    assert spell(71, 0, T.MINOR) == "B4" and spell(63, 0, T.MINOR) == "E-4"


def _score():
    return Score("23-1", "beethoven_piano_sonatas", (0, 1), [Bar(0, 96, 4, 4), Bar(96, 96, 4, 4)],
                 [Note(0, 24, 48, 1), Note(0, 48, 63, 0), Note(48, 48, 62, 0), Note(96, 96, 60, 0), Note(96, 96, 48, 1)],
                 [Chord(0, 0, 1, 0, "m", 0), Chord(48, 0, 1, 7, "M", 7), Chord(96, 0, 1, 0, "m", 0)], [Phrase(0, 96, "PAC")])


def test_tokens_and_transposition():
    t, bars = encode(_score())
    words = [VOCAB[i] for i in t]
    assert words[1] == "COMP_beethoven_middle"          # Appassionata
    assert len(bars) == 2 and words.count("CAD_PAC") == 2 and "PH_1" in words and "PH_0" in words
    up = shift_map(5)
    assert len(up) == V and VOCAB[up[ID["PITCH_0_60"]]] == "PITCH_0_65" and VOCAB[up[ID["KEY_9_1"]]] == "KEY_2_1"
    assert all(PLO <= int(VOCAB[i].split("_")[2]) <= PHI for i in up if VOCAB[i].startswith("PITCH"))
    assert up[ID["DUR_24"]] == ID["DUR_24"]


def _cs(*names):
    return [PlanChord(b, p, (0, 1), c) for b, p, c in names]


def test_cadences_are_real():
    i, V7, V_, iv = (0, "m", 0), (7, "Mm7", 7), (7, "M", 7), (5, "m", 5)
    args = dict(bars=4, bar_len=96, to=(0, 1), start_tonic=True, beat=24)
    pac = _cs((0, 0, i), (1, 0, iv), (2, 0, V7), (3, 0, i))
    assert Planner.valid(pac, cad="PAC", **args) and not Planner.valid(pac, cad="HC", **args)
    hc = _cs((0, 0, i), (1, 0, V7), (2, 0, iv), (3, 0, V_))
    assert Planner.valid(hc, cad="HC", **args) and not Planner.valid(hc, cad="PAC", **args)


def test_recapitulation_in_minor():
    """E flat major material restated in C minor keeps its scale degrees and its leading tone."""
    p = PhraseOut(Spec("S", 1, (3, 0)), [[Chord(0, 3, 0, 3, "M", 3), Chord(48, 3, 0, 10, "Mm7", 10)]],
                  [[Note(0, 24, 63, 0), Note(24, 24, 67, 0), Note(48, 24, 74, 0), Note(72, 24, 72, 0)]], [(3, 0)], "PAC")
    before = copy.deepcopy(p)
    q = transpose_phrase(p, -3, 0, 1)
    assert [n.pitch for n in q.notes[0]] == [60, 63, 71, 68]       # C Eb B Ab
    assert [c.name for c in q.chords[0]] == ["i", "V7"]
    assert [n.pitch for n in p.notes[0]] == [n.pitch for n in before.notes[0]]


def test_held_notes_let_go_when_the_harmony_moves():
    chords = [[Chord(0, 0, 1, 8, "Ger", 8), Chord(48, 0, 1, 7, "M", 7)]]     # Ger6 -> V in C minor
    bars = [[Note(0, 200, 60, 0), Note(0, 200, 67, 0), Note(48, 30, 62, 0)]]
    out = release(bars, chords, 96)
    assert out[0][0].dur == 72        # C is foreign to V: one beat of suspension, then released
    assert out[0][1].dur == 96        # G belongs to V: held, but not past the phrase
    assert out[0][2].dur == 30


def test_periods():
    assert [period_of(n) for n in ("1-1", "15-4", "16-1", "27-2", "28-1", "32-2")] == ["early", "early", "middle", "middle", "late", "late"]
    assert style_of("beethoven_auto", "29-3") == "beethoven_late" and style_of("mozart_piano_sonatas", "K279-1") == "classical"


def test_every_movement_fits_the_time_limit():
    for period in MOVEMENTS.values():
        for form, meter, bpm, energy, _ in period.values():
            assert seconds(form, meter, bpm, energy) <= MAX_SECONDS


def test_work_in_progress_survives_a_round_trip():
    sp = FORMS["sonata"][0](1)[0]
    p = PhraseOut(sp, [[Chord(0, 0, 1, 0, "m", 0)]], [[Note(0, 24, 60, 0), Note(0, 48, 36, 1)]], [(3, 2)], "HC", "i", {"score": 1.0})
    p.plan = [PlanChord(0, 0, (0, 1), (0, "m", 0))]
    st = dict(form="sonata", tonic=0, mode=1, meter="4/4", energy=1.0, name="x", seed=5, specs=FORMS["sonata"][0](1), done=[p])
    back = load_state(dump_state(st))
    q = back["done"][0]
    assert back["seed"] == 5 and q.spec.name == "P1" and q.notes == p.notes and q.chords == p.chords and q.plan == p.plan
