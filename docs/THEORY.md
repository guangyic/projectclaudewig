# What Beethoven's harmony looks like, measured

Source: the [DCML annotated corpus](https://github.com/DCMLab/beethoven_piano_sonatas), in which music theorists
labelled every chord, phrase and cadence. 64 sonata movements, 158,721 notes, 21,445 chord moves, 1,347 phrases.
Regenerate with `python -m claudewig.analysis` and `python -m claudewig.figures`; full tables are in
[`results/theory.json`](../results/theory.json).

## Chords pull towards each other

![Chord transitions](img/transitions.png)

* Dominants resolve. V7 goes to the tonic 57% of the time in major; V65, whose bass is the leading tone, 60%.
* Inversions have jobs. V2 has the chordal seventh in the bass, which must fall, so it goes to I6 (55%).
* Grouped by function, a dominant chord moves to a tonic chord 55% of the time and *backwards* to a pre-dominant only 4%.

2017's Ludwig drew a random chord for each bar, so none of this pull existed. That is a big part of why its music wandered.

## Chord phrases

A phrase is a small journey with a known destination.

| Ending | Share of phrases | Commonest last four chords |
|---|---|---|
| Perfect authentic (PAC) | 44% | `ii6 V V7 I` |
| Half (HC) | 29% | `V7 V V7 V`, `I ii6 II65 V` |
| Imperfect authentic (IAC) | 20% | `V I V I` |

![Phrase shape](img/phrases.png)

Phrase lengths peak at 4 and 8 bars, followed by 5 and 9: a regular phrase whose last chord arrives on the next downbeat.

## Where the music travels

| Home key | Time at home | Next most visited |
|---|---|---|
| Major | 67% | V (10%), i (6%) |
| Minor | 59% | III (12%), VI (9%), v (8%) |

That is sonata form seen from above: major movements take their second theme to the dominant, minor ones to the relative major.

## How pianists play it

The two right-hand panels above come from 126 recorded performances in [ASAP](https://github.com/fosfrancesco/asap-dataset),
aligned note by note to these annotations (94% of notes matched across the whole set). Beats stretch from about 4% over the
piece's median to about 20% at the phrase's end, while the playing gets softer. The top line is played roughly 10 velocity
units louder than the inner voices.

## How each finding is used

| Finding | Where it goes |
|---|---|
| Chord grammar, cadences, phrase lengths | `planner.py` learns whole phrases; a phrase is rejected unless its cadence is the one requested |
| Key travels | `compose.py` forms: second theme in V or III, returning in the home key |
| Harmony under every note | `tokens.py` tells the note model the key, chord, bass and bars left to the cadence |
| Surface habits (steps, leaps, repetition, spacing) | `norms.py` measures real phrases; the critic rejects drafts that fall outside them, dull or wild |
| Phrase-end broadening, melody voicing, pedalling | `perform.py` learns them from the aligned recordings |
