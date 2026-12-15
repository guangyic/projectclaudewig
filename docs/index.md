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
right.

The question is the same one I asked in 2017:

> **Can a machine learn to compose like the musical giants of the past?**

But nine years on, I can ask it more precisely:

> **Can it learn how Beethoven's *style changed* across his early, middle and late sonatas?**

---

## __2017 vs 2026: nine years in one table__

Before getting into the music, here's how much the ground has moved under a project like this.

| | Ludwig (2017) | Claudewig (2026) |
|---|---|---|
| **Language** | Python 2.7.14 | Python 3.13 (Python 2 reached end of life in January 2020) |
| **Deep learning library** | Keras 2.0.8 on TensorFlow 1.3.0 | PyTorch 2, plus a NumPy-only copy of each model for running them on a server |
| **Network** | 3-layer LSTM, 128 units a layer, a few hundred thousand parameters | Transformers: a 14-million-parameter note model (8 layers, 6 attention heads), a harmony planner, a performance model and a chord labeller |
| **Memory** | 100 tokens of context | 1,024 musical events, with every one visible at once |
| **Music library** | music21 4.1.0 | music21 9, mido, soundfile |
| **Training data** | A handful of Beethoven MIDI files per run, no labels | All 32 sonatas, plus 740 scores with every chord, phrase and cadence labelled by music theorists, plus 655 recorded performances lined up note by note |
| **Hardware** | CPU only, on my Mac and a Windows PC: 4 to 60 seconds an epoch, 700 epochs | The GPU built into an Apple M4 Pro: a little over an hour to train all four networks |
| **Music theory** | Random chord per bar | Learned from analysed scores: planned harmony, cadences, modulations, form |
| **Quality control** | Remove repeated notes | 8 drafts a phrase for the website, 12 for the sonata, judged by a critic against habits measured in real Beethoven |
| **Playback** | MuseScore 2.1 / PyGame MIDI, every note the same volume and dead on the beat | A model of real pianists' timing, dynamics and pedalling, recorded on a sampled Yamaha C5 grand |
| **Longest piece** | 24 bars | A three-movement, 25-minute sonata |
| **Sharing** | SoundCloud | A website anyone can use, and this page |
| **Who wrote the code** | Me, with Stack Overflow and the Keras docs | Claude, with me setting the direction |

### _What changed, and why it matters_

**The transformer.** "Attention Is All You Need", the paper that introduced the transformer, came out in June 2017,
while I was in the middle of the immersive. Ludwig never had a chance to use it. An LSTM reads music one step at a time and
has to squeeze everything it remembers into a small state that it passes forward, so by bar 8 it has mostly forgotten bar 1.
A transformer looks at its whole window at once and learns *which* earlier notes matter for the next one. For music that
matters a lot: a theme that comes back fifty bars later is the whole point of sonata form. Google's Music Transformer (2018)
and OpenAI's MuseNet (2019) showed this soon after, and today the same architecture runs ChatGPT and Claude.

**Large language models.** This is the biggest change, and the strangest to write about. Ludwig was built by me reading
documentation and debugging Keras errors at 2am. Claudewig was built by an LLM: Claude wrote the code, trained the
models, ran the evaluations, made the charts and wrote the first draft of this page, while I decided what to build and judged
the results. A rebuild far bigger than my whole 2017 capstone took a matter of days. It's worth being clear about what the LLM is *not*
doing, though. No language model composes the music. Every note comes from small models trained only on Beethoven, which run
on a laptop without any AI service. Claude was the engineer, not the composer.

**The libraries grew up.** In 2017 TensorFlow 1 meant building a static graph and running it in a session, and Keras
was the friendly layer that hid this. Since then TensorFlow 2 (2019) made Keras its official interface, Keras 3 (2023)
learned to run on several backends, and most research moved to PyTorch, which runs like normal Python. Python 2 is gone,
so none of my 2017 code runs as it was. (To play Ludwig on this page I rebuilt its network and loaded the 2017 weights by
hand.) music21, still maintained at MIT, went from version 4 to 9.

**Hardware.** In 2017 the advice was "if you have access to a cloud GPU or your own CUDA-enabled GPU, this will speed up
training significantly." I didn't, so I waited. Apple's own chips (2020) and PyTorch's support for them (2022) mean a
laptop now has a usable GPU. The note model is thirty times the size of Ludwig and trained in 45 minutes.

**Data.** This is the change I didn't see coming. In 2017 the best I could do was raw MIDI files, where a chord is just
some notes that happen to sound together. Since then, musicologists have published scores labelled by hand (the
[DCML corpora](https://github.com/DCMLab/distant_listening_corpus) from EPFL), and the
[ASAP dataset](https://github.com/fosfrancesco/asap-dataset) (2020) lined up hundreds of real performances with their
scores. The music theory I failed to code by hand in 2017 is now sitting in a spreadsheet, waiting to be learned from.

**Sound.** Ludwig's outputs went to SoundCloud as flat MIDI. Free, high-quality sample libraries like the
[Salamander Grand Piano](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html) (a Yamaha C5 recorded at 16
loudness levels) and a performance model make the same notes sound like someone is actually playing them. You can see the
difference in the spectrograms below.

**What didn't change.** The question, the data science workflow (get data, clean it, explore it, model it, evaluate it,
explain it) and the fact that the only test that really counts is whether people want to listen.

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

![Which chord follows which](img/transitions.png)

*Where Beethoven's chords go next. Each row is a chord, each column the chord that follows it, and each number the percentage of the time it happens. V7 goes home to I 57% of the time.*

![Phrase lengths and how pianists end a phrase](img/phrases.png)

*Phrases come in fours and eights (left), and real pianists slow down (middle) and get softer (right) as they reach a cadence.
The performance model learned both.*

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

Here is one phrase going through all three steps: the planned chords, the draft the critic kept, the draft it ranked
last, and the score of each of the eight drafts.

![One phrase through the planner, note model and critic](img/breakdown.png)

The last-placed draft is the interesting one. Almost every note fits the chords, but it holds and repeats them, so it
reads as harmony homework rather than music. The critic marks it down for that, just as it marks down drafts that
wander off the harmony.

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

![Spectrograms of Ludwig and Claudewig](img/spectrograms.png)

*Thirty seconds of each, on the same piano. Ludwig (top) comes in bursts of the same density, with every bar sounding
alike. Claudewig's sonata opening (middle) starts sparse and quiet, then builds, and its lines move steadily up and down.
The slow movement's third variation (bottom) has a melody that rises over steady accompaniment.*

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
and any of the 24 keys. Compose opens the movement Claudewig wrote ahead of time for that choice: 216 in all, each phrase
chosen from eight drafts by the critic.

Does the period choice really change the music? I checked by asking the note model how well it predicts six Beethoven
movements it never saw, under each period's label. The right period fitted best for four of the six, where guessing would
get two. The difference is small, except for late Beethoven: Op. 109 stood out clearly. Most of what makes early, middle
and late sound different here comes from the critic and the movement plans, not the note model itself.


---

## __A whole sonata__

The library pieces are single movements of up to five minutes. To test the long form, I gave Claudewig the architecture of
Beethoven's *Appassionata*, moved to C minor, and let it write the notes: three movements, about 25 minutes.
[Listen and read the guide, with diagrams of the form, keys and themes](grand_sonata/).

[![The sonata's form, phrase by phrase](grand_sonata/form.png)](grand_sonata/)

*Every phrase of the three movements, coloured by key. Striped blocks repeat or restate earlier material.*

![How loud and how busy the sonata is](grand_sonata/energy.png)

*How loud (red) and how busy (blue) the performance is, second by second, through all three movements.*

---

## __Areas for Improvement (2026 edition)__

* **The long argument.** Phrases are convincing; whole movements less so. Beethoven's developments take a motif
  apart and rebuild it. Claudewig restates and modulates.
* **Phrase rhythm.** Every phrase is 4 or 8 bars. Only a third of Beethoven's are; he stretches, overlaps and interrupts them.
* **The late style.** Only 16 late-period movements exist, so the late style has the least to learn from, and fugues,
  trills and variation sets are beyond it.
* **A listening test.** The John Smith test from 2017 is still the one that counts.

---

## __Conclusion__

In 2017 I wrote that this was "an elementary implementation of deep learning with regards to musical training and
production." The biggest difference now isn't the size of the network. It's that the music theory I couldn't encode by
hand is now *in the data*, measured from real scores, and the generator is built around it.


Happy music generation!
