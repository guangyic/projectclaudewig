<!--
DRAFT FOR GUANGYI. Not published anywhere yet. Written in your voice from your 2017 write-up;
please change anything that doesn't sound like you. Lines marked [CHECK] are things only you can say.
-->

# Project Claudewig: Music Generation, Nine Years Later

---

## __Introduction__

In 2017 I finished the Data Science Immersive at General Assembly with a capstone called
[Project Ludwig](https://guangyic.github.io/projectludwig/). With my background in neuroscience and classical music, I
wanted to know whether a machine could learn to compose like the musical giants of the past. I trained a three-layer
LSTM on Beethoven sonatas and called it Ludwig S.T. Meinung (the initials spell L.S.T.M., which I still think is funny).

A lot has happened in machine learning since then. The model behind ChatGPT, Claude and most of the AI in the news is the
*transformer*, published the same year I wrote Ludwig. So I wanted to see what my capstone would look like if I built it
again today.

This time I didn't build it alone. I worked with Claude, Anthropic's AI model, which wrote the code and ran the training
on my laptop while I set the direction. Hence the name: **Claude** + Lud**wig**. Sticking with the naming joke felt
right. [CHECK: add your own line about what working this way was like]

The question is the same one I asked in 2017:
1. Can a machine learn to compose like the musical giants of the past?

But nine years on I can ask it more precisely:
2. Can it learn how Beethoven's *style changed* across his early, middle and late sonatas?

---

## __Where Ludwig left off__

My 2017 write-up ended with a list of things I wanted to fix. Here they are, with what happened to each.

| What I wrote in 2017 | What Claudewig does |
|---|---|
| "The model makes the assumption that the time and key signature of the piece is constant." | Every chord carries its local key, so phrases modulate (to the dominant, the relative major, further in the development) and come home. |
| "The model does not yet know how to discriminate what is playable by human hands." | Each hand is generated separately, a hand cannot stretch beyond a tenth, and drafts with tangled or out-of-range hands are rejected. |
| "I extract the time signature and metronome markings, but do not use it for anything." | Meter shapes every bar, and a second model decides tempo, rubato and dynamics from real recordings. |
| "Writing the rules for basic music theory (tonic-predominant-dominant-tonic) proved difficult." | Instead of writing the rules, I measured them in music that theorists had already analysed, and built them into the generator. |

That last one is the heart of the new project, so it gets its own section.

---

## __The Old Way (2017)__

To recap, Ludwig worked like this:

```
Beethoven MIDI files
    ▼  music21: flatten everything into one line of notes and chords
    ▼  turn every note into a small "grammar" token, e.g.  C,0.250,<P4,m-2>
    ▼  3-layer LSTM (128 units each) learns to predict the next token
    ▼  for each of 24 bars: pick a RANDOM chord, let the LSTM fill in notes
    ▼  clean up repeated notes, clamp everything to octaves 3 to 7
MIDI file
```

The weak link is that random chord per bar. Real music doesn't choose its chords at random: every chord leans towards
the next one. Ludwig's notes were sensible enough locally, but the harmony underneath them wandered, so nothing ever
felt like it was going anywhere.

Here's what it sounded like, played on the same piano as the new pieces: [Ludwig 2017](https://projectclaudewig.vercel.app/audio/ludwig2017.m4a)

---

## __The New Way (2026)__

### _Step 1: Better data, the kind a music theorist would give you_

In 2017 I fed in raw MIDI files and the model had to guess which notes made up a chord. Since then, the
[Digital and Cognitive Musicology Lab](https://www.epfl.ch/labs/dcml/) at EPFL has published something remarkable:
hundreds of scores where theorists labelled **every chord, every phrase and every cadence** by hand. That covers 740 pieces
by Beethoven, Mozart, Bach, Chopin and others.

Beethoven's sonatas were only partly covered: 64 of the 102 movements. To get all 32 sonatas, Claude trained a model to
do what the annotators do, checked it against movements it had never seen (it names the chord root correctly 88% of the time
and the full chord 68% of the time), and used it to label the other 38 movements. Those automatic labels are noisier than
a person's, so they count for less in training.

### _Step 2: An intensive theory analysis_

Before generating anything, I wanted to know what Beethoven actually does. A few findings from 21,445 chord changes:

- **Chords pull towards each other.** A dominant seventh (V7) goes to the tonic (I) 57% of the time in major keys.
- **Inversions have jobs.** V2 has the seventh in the bass, which has to fall a step, and 55% of the time it resolves to I6.
- **Phrases have destinations.** 44% end on a perfect authentic cadence (the "full stop"), 29% on a half cadence (the
  "comma"). The commonest way to reach the full stop is ii6, V, V7, I.
- **Phrases come in fours and eights.** 4 and 8 bars are by far the most common phrase lengths.
- **Major and minor travel differently.** Major movements visit the dominant most; minor ones go to the relative major.
  That is sonata form, seen from a spreadsheet.

This is exactly the tonic, predominant, dominant, tonic logic I couldn't write rules for in 2017. Now it is learned
from data. The full analysis, with charts, is in [THEORY.md](THEORY.md).

### _Step 3: Planning the harmony first_

Remember "Dogs chase cats"? A network without memory gives you "Dogs dogs dogs chase cats chase". Ludwig had memory, but
its chords were random, which is a bit like writing a sentence where every noun is chosen out of a hat.

So Claudewig plans the chords first. A small transformer learned complete chord phrases. I can ask it for "eight bars
in C minor, ending on a half cadence, moving to E-flat major", and only plans that actually do that are accepted.

### _Step 4: Writing the notes_

The note model is a transformer, the same kind of network behind modern language models, with about 14 million
parameters. An LSTM passes its memory along one step at a time and gradually forgets. A transformer can look back at
everything in its window at once: about 1,000 musical events, against Ludwig's 100.

It is told the planned harmony, how many bars are left until the cadence, and which period it is writing in. Each
movement in the training data starts with a tag for Beethoven's early, middle or late period, so the same model learns
three related dialects.

### _Step 5: A critic_

My 2017 cleanup step only removed repeated notes. Now the generator writes eight drafts of every phrase and a critic
picks one. It checks the theory (do the notes on strong beats fit the chord? do dissonances resolve?) and compares each
draft with real phrases from the same period: how often the melody steps or leaps, how much it repeats, how thick the
chords are, how far apart the hands are. The critic penalises a draft that is too predictable as much as one that is too
chaotic, which matters more than I expected: left to itself, a generator picks the safest, dullest option.

### _Step 6: Form_

Ludwig wrote 24 bars with no beginning, middle or end. Claudewig writes whole movements: a first movement in sonata form
(exposition, development, recapitulation, coda), a slow movement in song form, and a minuet or scherzo with trio. Themes
come back, in the right key.

### _Step 7: Sounding like a real piano_

In 2017 every note was the same volume and exactly on the beat, played by a MIDI piano. Real pianists don't play like that.
I trained a second network on 655 recorded performances from the [ASAP dataset](https://github.com/fosfrancesco/asap-dataset),
lined up note by note with the score. It learned things like:

- slowing down by about 20% into the end of a phrase,
- playing the melody about 10 velocity units louder than the accompaniment,
- lifting the pedal when the harmony changes.

Then the performance is recorded on the [Salamander Grand Piano](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html),
a Yamaha C5 sampled at 16 different loudnesses, with dampers, resonance and a concert-hall reverb.

---

## __Results__

I compared six Claudewig movements (two from each period) with six real Beethoven movements the models never saw, cut into 4-bar windows.

| | In range of real Beethoven | Strong-beat notes that fit the harmony | Longest melody shared with training music |
|---|---|---|---|
| Real Beethoven (held out of training) | 90% | 91% | 25 notes |
| Claudewig | 98% | 95% | 15 notes |
| Claudewig without theory or critic | 84% | 91% | 16 notes |
| Ludwig 2017 | 71% | n/a | 7 notes |

A few honest caveats:

* The critic selects on similar measurements, so scoring above real Beethoven doesn't mean it beats Beethoven.
  It means Claudewig is more regular than he was. Beethoven broke his own habits on purpose.
* The plagiarism check looks for exact copies. A 15-note match is typically a scale or an arpeggio. Real Beethoven
  shares up to 25 notes with other composers the same way.
* Nobody has done a blind listening test yet, and that is the only test that would actually answer my 2017 question.

You can try it yourself at [projectclaudewig.vercel.app](https://projectclaudewig.vercel.app): pick a period, a movement
and any of the 24 keys. Compose opens the movement Claudewig wrote ahead of time for that choice, and you can also ask it
to write a brand-new one live. That takes five to fifteen minutes, because the free server is slow and it writes one
phrase at a time.

Does the period choice really change the music? I checked by asking the note model how well it predicts six Beethoven
movements it never saw, under each period's label. The right period fitted best for four of the six, where guessing would
get two. The difference is small, except for late Beethoven: Op. 109 stood out clearly. Most of what makes early, middle
and late sound different here comes from the critic and the movement plans, not the note model itself.

[CHECK: your own reaction after listening. Does the late-period music feel late? Which piece is your favourite?]

---

## __Areas for Improvement (2026 edition)__

* **The long argument.** Phrases are convincing; whole movements less so. Beethoven's developments take a motif
  apart and rebuild it. Claudewig restates and modulates.
* **Phrase rhythm.** Every phrase is 4 or 8 bars. Only a third of Beethoven's are; he stretches, overlaps and interrupts them.
* **The late style.** Only 16 late-period movements exist, so the late model has the least to learn from, and fugues,
  trills and variation sets are beyond it.
* **A listening test.** The John Smith test from 2017 is still the one that counts.

---

## __Conclusion__

In 2017 I wrote that this was "an elementary implementation of deep learning with regards to musical training and
production." The biggest difference now isn't the size of the network. It's that the music theory I couldn't encode by
hand is now *in the data*, measured from real scores, and the generator is built around it.

[CHECK: closing thought in your words, e.g. what this says about the 2017 question "is music inherently human?"]

Happy music generation!
