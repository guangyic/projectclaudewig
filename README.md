# Project Claudewig

Composes piano movements in the style of Beethoven, plays them with a touch learned from real pianists, and records them
on a sampled concert grand.

It is the 2026 rebuild of [Project Ludwig](https://github.com/guangyic/projectludwig), my 2017 General Assembly Data
Science capstone, which asked: *can a machine learn to compose like the musical giants of the past?*

## What changed in nine years

| | Ludwig, 2017 | Claudewig, 2026 |
|---|---|---|
| Harmony | a random chord for every bar | whole chord phrases that head for a chosen cadence and key |
| Learned from | Beethoven MIDI files, chords inferred | 17 keyboard and 3 quartet corpora with every chord, phrase and cadence labelled by theorists |
| Model | 3-layer LSTM, 100-token memory | 14M-parameter transformer, 1,024-token memory, told the harmony and distance to the cadence |
| Form | 24 unrelated bars | sonata, adagio or minuet, with themes that return and change key |
| Quality control | remove repeated notes | 12 or more drafts a phrase, judged against habits measured in real Beethoven |
| Performance | every note equally loud and exactly on the beat | timing, dynamics, articulation and pedal learned from 655 recorded performances |
| Sound | MIDI | Yamaha C5 sampled at 16 velocities, with dampers, string resonance and a hall |

## How it works

```
 form            compose.py      sonata / adagio / minuet: phrases, keys, cadences, returning themes
   ▼
 harmony         planner.py      "8 bars, C minor → E♭ major, half cadence"  →  i | [III:] V43 | I | V65 | I | vi | ii6 | V
   ▼
 notes           model.py        transformer writes 12-24 drafts of each phrase over that harmony
   ▼
 critic          norms.py        keeps the draft that behaves most like Beethoven: not too wild, not too dull
   ▼
 performance     perform.py      rubato, voicing, articulation, syncopated pedalling
   ▼
 piano           piano.py        audio            export.py   annotated sheet music, MIDI, piano roll
```

The harmonic analysis that drives this is written up, with charts, in **[docs/THEORY.md](docs/THEORY.md)**.

## Listen

`output/` holds one piece in each form: audio (`.m4a`), sheet music with Roman numerals (`.musicxml`, opens in
[MuseScore](https://musescore.org)), performance MIDI, a piano roll, and a log of every phrase's harmony and critic score.
`ludwig2017.m4a` is the original 2017 network, brought back to life by `scripts/ludwig2017.py` and recorded on the same piano.

| Piece | Length | Form |
|---|---|---|
| `sonata_C_minor_2` | 3 min | full sonata-form first movement: exposition, development, recapitulation, coda |
| `adagio_Ab_major_5` | 2 min | song form, A B A with coda |
| `minuet_D_major_1` | 1.5 min | minuet, trio, minuet |

## Does it work?

From `python -m claudewig.evaluate`. Music is cut into 4-bar windows; *in range* is the share of 12 surface measurements
(steps, leaps, repetition, spacing, rhythm...) falling within the 5th-95th percentile of real Beethoven phrases.

| | In range | Notes on strong beats that fit the harmony | Bass follows the harmony | Longest melody shared with training music |
|---|---|---|---|---|
| Real Beethoven, held out of training | 90% | 91% | 77% | 25 notes |
| **Claudewig** | **97%** | **96%** | **97%** | **16 notes** |
| Same model without theory steering or critic | 80% | 90% | 73% | 11 notes |
| Ludwig 2017 | 69% | n/a | n/a | 7 notes |

Read these with care:

* The critic selects on these same measurements, so 97% shows that it does its job, not that the music is better than
  Beethoven's. Scoring *above* the real thing means Claudewig is more regular than he was. He broke his own habits on purpose.
* Sharing a 16-note run is normal. Beethoven's own held-out movements share up to 25 notes (scales, arpeggios) with other
  composers. This check finds exact matches only, not close paraphrase.
* Ludwig 2017 is one 24-bar sample, seeded from a corpus file that only partly matches its saved weights.
* Nobody has run a blind listening test. That is the one that would really answer the 2017 question.

| Component | Held-out result |
|---|---|
| Harmony planner | chord perplexity 18.4, against 25.5 for a chord bigram |
| Note model | loss 0.686 per token, best at step 3,000; longer training and Beethoven-only fine-tuning both made it worse |
| Performance model | correlation with the pianist on unheard passages: dynamics 0.65, tempo 0.64, articulation 0.71, note timing 0.32 |

## Trained models

`models/` holds the three trained networks (planner, notes, performance). Copy them to `runs/` to compose without retraining.

## Run it

```bash
python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt
scripts/fetch_data.sh                          # ~1 GB of open data and piano samples
.venv/bin/python -m claudewig.planner train    # 10 min
.venv/bin/python -m claudewig.train_notes      # ~35 min to the best checkpoint on an M4 Pro
.venv/bin/python -m claudewig.perform_data && .venv/bin/python -m claudewig.perform
```

Then compose:

```bash
.venv/bin/python -m claudewig.generate --form sonata --key c --seed 7
```

Lower-case keys are minor (`c`, `f#`), upper-case major (`Ab`). Useful options: `--bpm`, `--energy 0.7..1.4`, `--drafts`,
`--meter`. `scripts/audition.py` writes several versions of each form and keeps the best.

## Known limits

* Phrases are strong, the long argument is weaker. Development sections restate and modulate; they do not yet take a
  motif apart the way Beethoven does.
* All phrases are 4 or 8 bars, but only a third of his are. He stretched and interrupted phrases constantly.
* A movement stays in one meter and one basic tempo. No trills or grace notes are written.
* Loudness across a whole movement follows the form's plan, not anything learned.

## Credits and licences

* Scores and analysis: [DCML corpora](https://github.com/DCMLab/distant_listening_corpus), CC BY-NC-SA 4.0. Hentschel, Rammos,
  Neuwirth, Moss & Rohrmeier, *An annotated corpus of tonal piano music from the long 19th century* (2024).
* Performances: [ASAP](https://github.com/fosfrancesco/asap-dataset), CC BY-NC-SA 4.0. Foscarin et al. (2020).
* Piano: [Salamander Grand Piano V3](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html) by Alexander Holm, CC BY 3.0.

The datasets are not redistributed here. Because they are non-commercial and share-alike, treat trained models and their
output as non-commercial too.
