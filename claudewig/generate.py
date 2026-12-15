"""Compose, perform and record a movement.

  python -m claudewig.generate --period middle --movement 1 --key c --seed 7
Lower-case keys are minor: c, f#, Eb, ab ...  Movements: 1 sonata-form allegro, 2 slow movement,
3 minuet or scherzo. --form/--meter/--bpm override the period's preset.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from . import theory as T
from .compose import FORMS, MOVEMENTS, Composer, movement
from .corpus import ROOT, TPQ
from .export import piano_roll, write_midi, write_musicxml
from .perform import Performer
from .piano import render


def realise(comp: Composer, perf: Performer, out: Path, form, key, seed=0, bpm=None, energy=1.0, style=None, audio=True, meter=None, title=None):
    out.mkdir(parents=True, exist_ok=True)
    tonic, mode = T.parse_note(key)
    title = title or f"{form.capitalize()} in {T.key_name(tonic, mode)}"
    s, ph = comp.compose(form, tonic, mode, meter=meter, energy=energy, name=title)
    bpm = bpm or FORMS[form][2]
    secs, spans = [], []
    for p, q in zip(s.phrases, ph):
        n = len(q.notes) * s.bars[0].length
        spans.append((p.start, p.start + n, *q.spec.dyn))
        if q.spec.section:
            secs.append((p.start, q.spec.section))
    notes, pedal, _, st = perf.play(s, bpm, style, spans, seed)
    stem = f"{comp.period}_{form}_{T.key_name(tonic, mode).replace(' ', '_').replace('#', 'sharp')}_{seed}"
    write_midi(notes, pedal, out / f"{stem}.mid")
    write_musicxml(s, out / f"{stem}.musicxml", title, secs, bpm)
    piano_roll(s, out / f"{stem}.png", title, secs)
    if audio:
        render(notes, pedal, out / f"{stem}.wav")
    (out / f"{stem}.json").write_text(json.dumps(dict(
        title=title, period=comp.period, form=form, meter=s.bars[0].num and f"{s.bars[0].num}/{s.bars[0].den}", seed=seed, bpm=bpm, interpretation=st, seconds=round(notes[-1][1], 1),
        phrases=[dict(name=q.spec.name, bars=len(q.notes), cadence=q.cad, harmony=q.roman, critic=q.critic) for q in ph]), indent=1))
    return s, ph, out / stem


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", choices=MOVEMENTS, default="middle")
    ap.add_argument("--movement", type=int, choices=(1, 2, 3), default=1)
    ap.add_argument("--form", choices=FORMS)
    ap.add_argument("--key", default="c")
    ap.add_argument("--meter")
    ap.add_argument("--bpm", type=float, help="quarter notes per minute")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--energy", type=float, help="scales rhythmic activity; try 0.7 to 1.4")
    ap.add_argument("--drafts", type=int, default=12, help="candidates written per phrase")
    ap.add_argument("--temp", type=float, default=0.95)
    ap.add_argument("--model", help="notes model (.npz); default assets/notes.npz")
    ap.add_argument("--out", default=str(ROOT / "output"))
    ap.add_argument("--no-audio", action="store_true")
    a = ap.parse_args()
    mv = movement(a.period, a.movement)
    c = Composer(a.model, a.seed, drafts=a.drafts, temp=a.temp, period=a.period)
    tonic, mode = T.parse_note(a.key)
    title = f"{mv['tempo']} in {T.key_name(tonic, mode)}"
    _, _, stem = realise(c, Performer(), Path(a.out), a.form or mv["form"], a.key, a.seed, a.bpm or mv["bpm"],
                         a.energy or mv["energy"], audio=not a.no_audio, meter=a.meter or mv["meter"], title=title)
    print("wrote", stem)


if __name__ == "__main__":
    main()
