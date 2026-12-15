# Project Claudewig

Composes piano movements in the style of Beethoven's early, middle or late sonatas, in any key, plays them with a touch
learned from real pianists, and records them on a sampled concert grand.

**Try it: [projectclaudewig.vercel.app](https://projectclaudewig.vercel.app)**. Choose a period, a movement and a key.

Read the write-up: [guangyic.github.io/projectclaudewig](https://guangyic.github.io/projectclaudewig/). Hear a whole
25-minute sonata in C minor, after the *Appassionata*: [the sonata and its diagrams](https://guangyic.github.io/projectclaudewig/grand_sonata/).

It is the 2026 rebuild of [Project Ludwig](https://github.com/guangyic/projectludwig), my 2017 General Assembly Data
Science capstone, which asked: *can a machine learn to compose like the musical giants of the past?*

## What changed in nine years

| | Ludwig, 2017 | Claudewig, 2026 |
|---|---|---|
| Harmony | a random chord for every bar | whole chord phrases that head for a chosen cadence and key |
| Learned from | Beethoven MIDI files, chords inferred | all 32 sonatas (102 movements) plus 17 keyboard and 3 quartet corpora, with every chord, phrase and cadence labelled |
| Style | one Beethoven | early (Sonatas 1–15), middle (16–27) and late (28–32) Beethoven, chosen per piece |
| Model | 3-layer LSTM, 100-token memory | 14M-parameter transformer, 1,024-token memory, told the harmony and distance to the cadence |
| Form | 24 unrelated bars | sonata, adagio or minuet, with themes that return and change key |
| Quality control | remove repeated notes | 8 to 12 drafts a phrase (8 for the website's library, 12 for the grand sonata), judged against habits measured in real Beethoven |
| Performance | every note equally loud and exactly on the beat | timing, dynamics, articulation and pedal learned from 655 recorded performances |
| Sound | MIDI | Yamaha C5 sampled at 16 velocities, with dampers, string resonance and a hall |

## How it works

```
 form            compose.py      sonata / adagio / minuet: phrases, keys, cadences, returning themes
   ▼
 harmony         planner.py      "8 bars, C minor → E♭ major, half cadence"  →  i | [III:] V43 | I | V65 | I | vi | ii6 | V
   ▼
 notes           model.py        transformer writes 8-24 drafts of each phrase over that harmony
   ▼
 critic          norms.py        keeps the draft that behaves most like Beethoven: not too wild, not too dull
   ▼
 performance     perform.py      rubato, voicing, articulation, syncopated pedalling
   ▼
 piano           piano.py        audio            export.py   annotated sheet music, MIDI, piano roll
```

The harmonic analysis that drives this is written up, with charts, in **[docs/THEORY.md](docs/THEORY.md)**.

### All 32 sonatas

Music theorists have labelled the harmony of 64 of the 102 sonata movements (the DCML corpus). For the other 38, a
labeller network (`labeller.py`, dilated convolutions over eighth-note frames) reads the notes and writes the key, chord,
bass and cadences. Its held-out accuracy on Beethoven:

| Key | Chord root | Chord type | Bass | Whole chord | Cadences found / cadences real |
|---|---|---|---|---|---|
| 71% | 88% | 85% | 79% | 68% | 53% precision, 55% recall |

27 of those 38 movements have notes in the DCML corpus without harmony labels. The other 11 (Sonatas 22, 25, 27 and 28)
come from Craig Sapp's [Humdrum edition](https://github.com/craigsapp/beethoven-piano-sonatas) (`kern.py`). The machine
labels are less reliable than a theorist's, so those movements count for less in training.

### Periods

Every phrase carries a period token, early, middle or late. Each period also has its own critic, measured from that
period's own phrases, and its own movement plans. The early first movement is a 4/4 Allegro at 132; the late one is a
3/4 Moderato cantabile at 112.

Does the token do anything? `period_eval.py` scores six held-out movements under each token. The true period fitted best
for 4 of 6, where chance is 2, but the average advantage is small (0.026 nats a token). Late is the clearest: Op. 109's
first movement fits the late token 0.12 nats better than the others. Much of what separates the periods lives in the
critic and the movement plans, not the note model.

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

From `python -m claudewig.evaluate`: six movements per row, spread over the three periods. Music is cut into 4-bar windows; *in range* is the share of 12 surface measurements
(steps, leaps, repetition, spacing, rhythm...) falling within the 5th-95th percentile of real Beethoven phrases.

| | In range | Notes on strong beats that fit the harmony | Bass follows the harmony | Longest melody shared with training music |
|---|---|---|---|---|
| Real Beethoven, held out of training | 90% | 91% | 77% | 25 notes |
| **Claudewig** | **98%** | **95%** | **98%** | **15 notes** |
| Same model without theory steering or critic | 84% | 91% | 88% | 16 notes |
| Ludwig 2017 | 71% | n/a | n/a | 7 notes |

Read these with care:

* The critic selects on these same measurements, so 98% shows that it does its job, not that the music is better than
  Beethoven's. Scoring *above* the real thing means Claudewig is more regular than he was. He broke his own habits on purpose.
* Sharing a 15-note run is normal. Beethoven's own held-out movements share up to 25 notes (scales, arpeggios) with other
  composers. This check finds exact matches only, not close paraphrase.
* Ludwig 2017 is one 24-bar sample, seeded from a corpus file that only partly matches its saved weights.
* Nobody has run a blind listening test. That is the one that would really answer the 2017 question.

| Component | Held-out result |
|---|---|
| Harmony planner | chord perplexity 17.8, against 25.5 for a chord bigram (18.4 before all 32 sonatas) |
| Labeller | see "All 32 sonatas" above |
| Note model | loss 0.657 per token, best at step 4,500 (0.686 before all 32 sonatas and the period tokens) |
| Performance model | correlation with the pianist on unheard passages: dynamics 0.65, tempo 0.64, articulation 0.71, note timing 0.32 |

## The website

`web/` is the site, deployed on Vercel. Nothing calls a paid AI service: the models are this project's own, exported
to numpy (`npmodel.py`, checked against PyTorch to 0.00002), so the server needs only numpy and mido.

* **Compose** opens a movement written ahead of time for that period, movement and key: 216 in all, eight drafts a
  phrase (`scripts/library.py`).
* Live composing is switched off on the public site for now: on Vercel's free CPUs a movement took five to fifteen
  minutes. The stateless service is still here (`web/api/compose.py`: each request writes one phrase and hands the work
  in progress back to the browser) and runs locally with `scripts/serve_local.py`; it is left out of the deploy by
  `web/.vercelignore`.
* The browser plays it on the Salamander samples (4 velocity layers, 30 notes, AAC) with dampers and pedal.

```bash
.venv/bin/python scripts/build_web.py      # copy the runtime code, models and presets into web/
.venv/bin/python scripts/serve_local.py    # http://localhost:8765
cd web && npx vercel deploy --prod
```

## Trained models

`models/` holds the trained networks: harmony planner, note model, performance model and labeller, as PyTorch
checkpoints and as the numpy files the site uses. Copy the `.pt` files to `runs/` and the `.npz` files to `assets/` to
compose without retraining.

## Run it

```bash
python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt
scripts/fetch_data.sh                          # ~1 GB of open data and piano samples
.venv/bin/python -m claudewig.labeller train && .venv/bin/python -m claudewig.labeller label   # 6 min
.venv/bin/python -m claudewig.planner train    # 10 min
.venv/bin/python -m claudewig.train_notes      # 45 min to the best checkpoint on an M4 Pro
.venv/bin/python -m claudewig.perform_data && .venv/bin/python -m claudewig.perform
```

Then compose:

```bash
.venv/bin/python -m claudewig.generate --period late --movement 2 --key E --seed 7
```

Lower-case keys are minor (`c`, `f#`), upper-case major (`Ab`). Movements: 1 sonata-form allegro, 2 slow movement,
3 minuet or scherzo. Useful options: `--form`, `--bpm`, `--energy 0.7..1.4`, `--drafts`, `--meter`.
`scripts/library.py` pre-composes every period, movement and key for the website; `scripts/showcase.py` picks the best of them and records them.

## Known limits

* Phrases are strong, the long argument is weaker. Development sections restate and modulate; they do not yet take a
  motif apart the way Beethoven does.
* All phrases are 4 or 8 bars, but only a third of his are. He stretched and interrupted phrases constantly.
* A movement stays in one meter and one basic tempo. No trills or grace notes are written.
* Loudness across a whole movement follows the form's plan, not anything learned.

## Credits and licences

* Scores and analysis: [DCML corpora](https://github.com/DCMLab/distant_listening_corpus), CC BY-NC-SA 4.0. Hentschel, Rammos,
  Neuwirth, Moss & Rohrmeier, *An annotated corpus of tonal piano music from the long 19th century* (2024).
* Four sonatas' notes (22, 25, 27, 28): Craig Sapp's Humdrum edition of the Dukas edition (1915, public domain), used
  for training only and not redistributed.
* Performances: [ASAP](https://github.com/fosfrancesco/asap-dataset), CC BY-NC-SA 4.0. Foscarin et al. (2020).
* Piano: [Salamander Grand Piano V3](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html) by Alexander Holm, CC BY 3.0.

The datasets are not redistributed here. Because they are non-commercial and share-alike, treat trained models and their
output as non-commercial too.
