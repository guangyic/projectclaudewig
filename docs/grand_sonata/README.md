# Sonata in C minor, after the Appassionata

*Composed by Claudewig's own models on a Mac; no outside AI service was used. Part of [Project Claudewig](../).*

About **25:12** in three movements, played on a sampled Yamaha grand (the Salamander Grand Piano). Movement II runs straight into III without a break. Each movement's player is below, with its listening guide.

The whole sonata as one file, and each movement's MIDI, MusicXML score and piano roll, are in [output/grand_sonata](https://github.com/guangyic/projectclaudewig/tree/main/output/grand_sonata).

## The plan

Beethoven's Op. 57 is in F minor. This keeps its architecture and moves it to C minor: every landmark below is the Appassionata's, transposed. The models choose the harmony and write every note; the plan decides only where the music goes, how long each phrase is, how busy and how loud it should be, and which earlier phrase it should grow from.

| | Appassionata (F minor) | This sonata |
|---|---|---|
| I | Allegro assai, F minor; theme restated in G♭ (Neapolitan); second theme A♭ major; closing A♭ minor; development from E major; coda with Più allegro | Allegro assai, C minor; theme restated in D♭; second theme E♭ major; closing E♭ minor; development from B major (C♭); coda with Più allegro |
| II | Andante con moto, D♭ major: theme and variations, ends on a diminished seventh, attacca | Andante con moto, A♭ major: theme, four variations (the fourth in the minor), theme again, diminished seventh, attacca |
| III | Allegro ma non troppo, F minor; second theme in C minor; development and recapitulation repeated; Presto coda | Allegro ma non troppo, C minor; second theme in G minor; development and recapitulation repeated; Presto coda |

## Diagrams

**Form and keys.** Every phrase as a block, coloured by key (warm: home and its relatives; blue: flat side; green: sharp side). Hatched blocks are restated, not newly written.

![form](form.png)

**The key journey** across all three movements, on the circle of fifths.

![keys](keys.png)

**Energy:** loudness and note density of the actual performance.

![energy](energy.png)

**Where the material comes from:** repeats, variations, answers and development, as arcs.

![themes](themes.png)

**Harmony:** each movement's chord vocabulary.

![harmony](harmony.png)

## I. Allegro assai (C minor, 9:43)

<audio controls preload="none" src="audio/1_allegro.m4a"></audio>

Only one of three attempts finished (the others stalled on a coda phrase). Mean critic score 0.73, weakest phrase 0.21 (scores run roughly −1 to 1; below 0 means the critic had doubts).

### Listening guide

| Time | Bar | Section |
|---|---|---|
| 0:00 | 1 | Exposition: the first theme, pianissimo (C minor) |
| 0:07 | 5 | The same theme a semitone higher (Neapolitan) (D♭ major) |
| 0:22 | 13 | Outburst, fortissimo (C minor) |
| 0:43 | 25 | Transition (C minor) |
| 1:05 | 37 | Second theme, relative major, from the first theme's rhythm (E♭ major) |
| 1:40 | 57 | Closing theme in the relative major's minor (E♭ minor) |
| 2:16 | 77 | Exposition repeated (C minor) |
| 4:32 | 153 | Development: the first theme in C flat (B major) |
| 5:35 | 189 | The second theme in the submediant (A♭ major) |
| 6:16 | 213 | Retransition: hammering the dominant (C minor) |
| 6:37 | 225 | Recapitulation, now agitated (C minor) |
| 7:06 | 241 | Transition, turning to the tonic major (C minor) |
| 7:20 | 249 | Second theme in the tonic major (C major) |
| 7:55 | 269 | Closing theme in the tonic minor (C minor) |
| 8:24 | 285 | Coda: the theme in the Neapolitan again (D♭ major) |
| 9:13 | 313 | Più allegro (C minor) |
| 9:36 | 329 | Dying away (C minor) |

<details markdown="1"><summary>Every phrase, with its harmony and critic score (for musicians)</summary>

| Bar | Phrase | Key · cadence | Harmony (one bar per ¦) | Comes from | Critic |
|---|---|---|---|---|---|
| 1 | P1 | C minor · HC | i ¦ VI ¦ iio6 ¦ V | new | 0.41 |
| 5 | P2 | D♭ major · HC | I ¦ vi ¦ ii6 ¦ V | repeats P1 | – |
| 9 | P3 | C minor · HC | i ¦ V6 ¦ i ¦ V | develops P1 | 0.99 |
| 13 | P4 | C minor · PAC | i I7 ¦ iv ¦ V ¦ i | develops P1 | 0.21 |
| 17 | P5 | C minor · HC | i ¦ VI ¦ Ger6 ¦ V | answers P1 | 0.63 |
| 21 | P6 | C minor · HC | i ¦ iv ¦ V | develops P4 | 0.75 |
| 25 | TR1 | C minor · HC | i ¦ viio6 ¦ i6 iio6 ¦ V VI ¦ [bIII:] V7 V ¦ V7 vi ¦ II2 V65 ¦ I V | develops P1 | 0.93 |
| 33 | TR2 | E♭ major · HC | I ¦ V6 ¦ I2 IV6 ¦ It6 V | new | 0.58 |
| 37 | S1 | E♭ major · HC | I ¦ IV ¦ I6 ¦ V | develops P1 | 0.9 |
| 41 | S2 | E♭ major · PAC | I ¦ IV ¦ V ¦ I | answers S1 | 0.45 |
| 45 | S3 | E♭ major · HC | I ¦ V43 ¦ I6 I ¦ V64 V2 ¦ I6 V2 ¦ I6 ¦ ii6 II65 ¦ V | develops S1 | 0.95 |
| 53 | S4 | E♭ major · PAC | I ¦ IV ¦ V V7 ¦ I | answers S1 | 0.85 |
| 57 | CL1 | E♭ minor · PAC | i ¦ V65 ¦ i ¦ V43 ¦ i ¦ i6 i ¦ iv V ¦ i | new | 0.88 |
| 65 | CL2 | E♭ minor · PAC | i ¦ V65 ¦ i ¦ viio ¦ i ¦ iv ¦ V V7 ¦ i | answers CL1 | 0.86 |
| 73 | CL3 | E♭ minor · PAC | i VI i64 #ivo7 ¦ i64 VI i64 #ivo7 ¦ V V7 ¦ i | develops P1 | 0.23 |
| 77 | P1' | C minor · HC | i ¦ VI ¦ iio6 ¦ V | repeats P1 | – |
| 81 | P2' | D♭ major · HC | I ¦ vi ¦ ii6 ¦ V | repeats P2 | – |
| 85 | P3' | C minor · HC | i ¦ V6 ¦ i ¦ V | repeats P3 | – |
| 89 | P4' | C minor · PAC | i I7 ¦ iv ¦ V ¦ i | repeats P4 | – |
| 93 | P5' | C minor · HC | i ¦ VI ¦ Ger6 ¦ V | repeats P5 | – |
| 97 | P6' | C minor · HC | i ¦  ¦ iv ¦ V | repeats P6 | – |
| 101 | TR1' | C minor · HC | i ¦ viio6 ¦ i6 iio6 ¦ V VI ¦ V7 V ¦ V7 vi ¦ II2 V65 ¦ I V | repeats TR1 | – |
| 109 | TR2' | E♭ major · HC | I ¦ V6 ¦ I2 IV6 ¦ It6 V | repeats TR2 | – |
| 113 | S1' | E♭ major · HC | I ¦ IV ¦ I6 ¦ V | repeats S1 | – |
| 117 | S2' | E♭ major · PAC | I ¦ IV ¦ V ¦ I | repeats S2 | – |
| 121 | S3' | E♭ major · HC | I ¦ V43 ¦ I6 I ¦ V64 V2 ¦ I6 V2 ¦ I6 ¦ ii6 II65 ¦ V | repeats S3 | – |
| 129 | S4' | E♭ major · PAC | I ¦ IV ¦ V V7 ¦ I | repeats S4 | – |
| 133 | CL1' | E♭ minor · PAC | i ¦ V65 ¦ i ¦ V43 ¦ i ¦ i6 i ¦ iv V ¦ i | repeats CL1 | – |
| 141 | CL2' | E♭ minor · PAC | i ¦ V65 ¦ i ¦ viio ¦ i ¦ iv ¦ V V7 ¦ i | repeats CL2 | – |
| 149 | CL3' | E♭ minor · PAC | i VI i64 #ivo7 ¦ i64 VI i64 #ivo7 ¦ V V7 ¦ i | repeats CL3 | – |
| 153 | D1 | B major · HC | I ¦ vi ¦ ii6 ¦ V | repeats P1 | – |
| 157 | D2 | B major · HC | I [iv:] V ¦ #ivo7 ¦ V iv6 ¦ V #ivo43 ¦ V ii%43 ¦ V Ger6 ¦ V Ger6 ¦ V | develops P1 | 0.67 |
| 165 | D2b | E minor · HC | i ¦ VI ¦ III43 ¦ VI ¦ Ger6 ¦ i64 ¦ It6 ¦ V | develops S1 | 0.91 |
| 173 | D3 | E minor · HC | i [bVI:] III ¦ vi ii6 ¦ ii viio ¦ I viio6 ¦ I IV ¦ ii V7 ¦ I #ivo6 ¦ V | develops P4 | 0.43 |
| 181 | D4 | C major · HC | v [bVI:] I ¦ IV ii ¦ V43 V65 ¦ I V43 ¦ I6 ¦ viio6 I6 ¦ IV II65 ¦ V | develops TR1 | 0.99 |
| 189 | D5 | A♭ major · HC | I ¦ IV ¦ I6 ¦ V | repeats S1 | – |
| 193 | D6 | A♭ major · HC | I ¦ IV ¦ [vi:] iv6 iv ¦ V | answers D5 | 0.22 |
| 197 | D7 | F minor · HC | i ¦ V6 i ¦ V ¦ i ¦ viio6 ¦ i6 ¦ [v:] iv6 ¦ V | develops P4 | 0.91 |
| 205 | D7b | C minor · HC | V7 ¦ i ¦ V7 ¦ VI ¦ VI7 ¦ VI ¦ #ivo7 ¦ V | develops P1 | 0.99 |
| 213 | D8 | C minor · HC | i ¦ ii%2 ¦ viio7 ¦ i ¦ #ivo7 ¦ V ¦ iv ¦ V | develops P3 | 0.91 |
| 221 | D9 | C minor · HC | i ¦ VI ¦ Ger6 ¦ V | develops P1 | 0.67 |
| 225 | R1 | C minor · HC | i ¦ VI ¦ iio6 ¦ V | repeats P1 | – |
| 229 | R2 | D♭ major · HC | I ¦ vi ¦ ii6 ¦ V | repeats P2 | – |
| 233 | R3 | C minor · HC | i ¦ V6 ¦ i ¦ V | repeats P3 | – |
| 237 | R4 | C minor · PAC | i I7 ¦ iv ¦ V ¦ i | repeats P4 | – |
| 241 | RT | C minor · HC | i ¦ VI ¦ #ivo7 ¦ V [I:] iv6 Ger6 ¦ V V7 ¦ I #ivo v ¦ ii #ivo6 V #ivo7 ¦ V | develops TR1 | 0.85 |
| 249 | RS1 | C major · HC | I ¦ IV ¦ I6 ¦ V | repeats S1 | – |
| 253 | RS2 | C major · PAC | I ¦ IV ¦ V ¦ I | repeats S2 | – |
| 257 | RS3 | C major · HC | I ¦ V43 ¦ I6 I ¦ V64 V2 ¦ I6 V2 ¦ I6 ¦ ii6 II65 ¦ V | repeats S3 | – |
| 265 | RS4 | C major · PAC | I ¦ IV ¦ V V7 ¦ I | repeats S4 | – |
| 269 | RC1 | C minor · PAC | i ¦ V65 ¦ i ¦ V43 ¦ i ¦ i6 i ¦ iv V ¦ i | repeats CL1 | – |
| 277 | RC2 | C minor · PAC | i ¦ V65 ¦ i ¦ viio ¦ i ¦ iv ¦ V V7 ¦ i | repeats CL2 | – |
| 285 | C1 | D♭ major · HC | I ¦ vi ¦ ii6 ¦ V | repeats P1 | – |
| 289 | C2 | D♭ major · HC | I6 ¦ I43 ¦ I ¦ [vii:] V2 ¦ i6 ¦ V65 i ¦ iio6 #ivo7 ¦ V | develops P1 | 0.88 |
| 297 | C3 | C minor · HC | i ¦ V7 ¦ i ¦ i2 ¦ VI ¦ i64 ¦ Ger6 ¦ V | develops S1 | 0.86 |
| 305 | C3b | C minor · HC | i ¦ iv6 ¦ iv ¦ #iiio6 ¦ iv6 ¦ It6 ¦ V | develops P1 | 0.73 |
| 313 | C4 | C minor · PAC | i ¦ iv6 ¦ Ger6 ¦ V ¦ viio43 ¦ i6 ¦ iio6 V7 ¦ i | develops P4 | 0.99 |
| 321 | C5 | C minor · PAC | i ¦ iv6 ¦ iio ¦ V65 ¦ i ¦ iv ¦ V ¦ i | answers C4 | 0.93 |
| 329 | C6 | C minor · PAC | i V43 ¦ i VI ¦ iio6 V ¦ i | develops P1 | 0.27 |

</details>

## II. Andante con moto (A♭ major, 7:59)

<audio controls preload="none" src="audio/2_andante.m4a"></audio>

The best of 3 complete versions. Mean critic score 0.41, weakest phrase -0.3 (scores run roughly −1 to 1; below 0 means the critic had doubts).

### Listening guide

| Time | Bar | Section |
|---|---|---|
| 0:00 | 1 | Theme: Andante con moto, a hymn in the submediant (A♭ major) |
| 1:25 | 33 | Variation 1: the theme in syncopated eighths (A♭ major) |
| 2:54 | 65 | Variation 2: sixteenths (A♭ major) |
| 4:14 | 97 | Variation 3: thirty-seconds (A♭ major) |
| 5:39 | 129 | Variation 4: minore (A♭ minor) |
| 7:06 | 161 | The theme returns (A♭ major) |
| 7:48 | 177 | Breaks off on a diminished seventh: attacca (A♭ major) |

<details markdown="1"><summary>Every phrase, with its harmony and critic score (for musicians)</summary>

| Bar | Phrase | Key · cadence | Harmony (one bar per ¦) | Comes from | Critic |
|---|---|---|---|---|---|
| 1 | T1 | A♭ major · HC | I viio6 ¦ I6 I ¦ ii V6 ¦ I I6 ¦ ii65 II65 ¦ V #ivo6 ¦ V II65 ¦ V | new | 0.08 |
| 9 | T1' | A♭ major · HC | I viio6 ¦ I6 I ¦ ii V6 ¦ I I6 ¦ ii65 II65 ¦ V #ivo6 ¦ V II65 ¦ V | repeats T1 | – |
| 17 | T2 | A♭ major · PAC | I ¦ V7 ¦ I ¦ V ¦ V7 ¦ I | develops T1 | 0.18 |
| 25 | T2' | A♭ major · PAC | I ¦  ¦ V7 ¦  ¦ I ¦ V ¦ V7 ¦ I | repeats T2 | – |
| 33 | V1a | A♭ major · HC | I viio6 ¦ I6 I ¦ ii V6 ¦ I I6 ¦ ii65 II65 ¦ V #ivo6 ¦ V II65 ¦ V | varies T1 | -0.13 |
| 41 | V1a' | A♭ major · HC | I viio6 ¦ I6 I ¦ ii V6 ¦ I I6 ¦ ii65 II65 ¦ V #ivo6 ¦ V II65 ¦ V | repeats V1a | – |
| 49 | V1b | A♭ major · PAC | I ¦  ¦ V7 ¦  ¦ I ¦ V ¦ V7 ¦ I | varies T2 | 0.42 |
| 57 | V1b' | A♭ major · PAC | I ¦  ¦ V7 ¦  ¦ I ¦ V ¦ V7 ¦ I | repeats V1b | – |
| 65 | V2a | A♭ major · HC | I viio6 ¦ I6 I ¦ ii V6 ¦ I I6 ¦ ii65 II65 ¦ V #ivo6 ¦ V II65 ¦ V | varies T1 | 0.68 |
| 73 | V2a' | A♭ major · HC | I viio6 ¦ I6 I ¦ ii V6 ¦ I I6 ¦ ii65 II65 ¦ V #ivo6 ¦ V II65 ¦ V | repeats V2a | – |
| 81 | V2b | A♭ major · PAC | I ¦  ¦ V7 ¦  ¦ I ¦ V ¦ V7 ¦ I | varies T2 | 0.74 |
| 89 | V2b' | A♭ major · PAC | I ¦  ¦ V7 ¦  ¦ I ¦ V ¦ V7 ¦ I | repeats V2b | – |
| 97 | V3a | A♭ major · HC | I viio6 ¦ I6 I ¦ ii V6 ¦ I I6 ¦ ii65 II65 ¦ V #ivo6 ¦ V II65 ¦ V | varies T1 | 0.59 |
| 105 | V3a2 | A♭ major · HC | I viio6 ¦ I6 I ¦ ii V6 ¦ I I6 ¦ ii65 II65 ¦ V #ivo6 ¦ V II65 ¦ V | varies T1 | 0.58 |
| 113 | V3b | A♭ major · PAC | I ¦  ¦ V7 ¦  ¦ I ¦ V ¦ V7 ¦ I | varies T2 | 0.64 |
| 121 | V3b2 | A♭ major · PAC | I ¦  ¦ V7 ¦  ¦ I ¦ V ¦ V7 ¦ I | varies T2 | 0.68 |
| 129 | V4a | A♭ minor · HC | i viio6 ¦ i6 i ¦ iio V6 ¦ i i6 ¦ ii%65 Fr6 ¦ V #ivo ¦ V Fr6 ¦ V | varies T1 | 0.75 |
| 137 | V4a' | A♭ minor · HC | i viio6 ¦ i6 i ¦ iio V6 ¦ i i6 ¦ ii%65 Fr6 ¦ V #ivo ¦ V Fr6 ¦ V | repeats V4a | – |
| 145 | V4b | A♭ minor · PAC | i ¦  ¦ V7 ¦  ¦ i ¦ V ¦ V7 ¦ i | varies T2 | 0.47 |
| 153 | V4b' | A♭ minor · PAC | i ¦  ¦ V7 ¦  ¦ i ¦ V ¦ V7 ¦ i | repeats V4b | – |
| 161 | TR1 | A♭ major · HC | I viio6 ¦ I6 I ¦ ii V6 ¦ I I6 ¦ ii65 II65 ¦ V #ivo6 ¦ V II65 ¦ V | repeats T1 | – |
| 169 | TR2 | A♭ major · PAC | I ¦  ¦ V7 ¦  ¦ I ¦ V ¦ V7 ¦ I | repeats T2 | – |
| 177 | END | A♭ major · PAC | I ¦ ii6 ¦ V V7 ¦ I | develops T1 | -0.3 |

</details>

## III. Allegro ma non troppo – Presto (C minor, 7:14)

<audio controls preload="none" src="audio/3_finale.m4a"></audio>

The best of 3 complete versions. Mean critic score 0.44, weakest phrase -0.61 (scores run roughly −1 to 1; below 0 means the critic had doubts).

### Listening guide

| Time | Bar | Section |
|---|---|---|
| 0:00 | 1 | Introduction: hammered chords (C minor) |
| 0:10 | 9 | First theme: perpetual motion (C minor) |
| 0:45 | 41 | Transition (C minor) |
| 0:53 | 49 | Second theme, in the minor dominant (G minor) |
| 1:17 | 73 | Closing (G minor) |
| 1:35 | 89 | Development: a new theme in the subdominant (F minor) |
| 2:27 | 137 | Retransition over the dominant (C minor) |
| 2:44 | 153 | Recapitulation (C minor) |
| 3:10 | 177 | Transition, staying home (C minor) |
| 3:19 | 185 | Second theme in the tonic (C minor) |
| 4:01 | 225 | Development and recapitulation repeated (F minor) |
| 6:27 | 361 | Coda: Presto, a new stamping tune (C minor) |
| 7:08 | 409 | Final cadences (C minor) |

<details markdown="1"><summary>Every phrase, with its harmony and critic score (for musicians)</summary>

| Bar | Phrase | Key · cadence | Harmony (one bar per ¦) | Comes from | Critic |
|---|---|---|---|---|---|
| 1 | IN1 | C minor · HC | i6 viio6 ¦ i6 viio6 ¦ i iio6 ¦ V | new | -0.35 |
| 5 | IN2 | C minor · HC | i i6 ¦ viio6 i6 ¦ V43 i ¦ iio6 V | develops IN1 | -0.61 |
| 9 | P1 | C minor · HC | i ¦ iv ¦ V ¦ i6 ¦ viio43 ¦ i6 ¦ Ger6 ¦ V | new | 0.65 |
| 17 | P2 | C minor · PAC | i ¦ iv i6 ¦ viio6 ¦ i6 iio6 ¦ V ¦ Ger6 ¦ V ¦ i | answers P1 | 0.83 |
| 25 | P3 | C minor · HC | i6 ¦ viio6 ¦ i ¦ V65 ¦ i ¦ V6 V43 ¦ i6 It6 ¦ V | develops P1 | 0.61 |
| 33 | P4 | C minor · PAC | i6 ¦ viio6 ¦ i6 ¦ V65 ¦ i ¦ iv ¦ V V7 ¦ i | answers P3 | -0.02 |
| 41 | TR | C minor · HC | i V43 ¦ i6 V64 ¦ i VI ¦ [v:] Ger6 ¦ V V7 ¦ i i64 ¦ #ivo7 ¦ V | develops P1 | 0.17 |
| 49 | S1 | G minor · HC | i ¦ V43 ¦ i6 ¦ V2 ¦ i6 ¦ V43 ¦ i ¦ V | new | 0.64 |
| 57 | S2 | G minor · PAC | i ¦ V43 ¦ i6 ¦ V65 ¦ i ¦ iv ¦ V ¦ i | answers S1 | 0.71 |
| 65 | S3 | G minor · HC | i6 ¦ viio6 ¦ i6 ¦ V6 ¦ i iv ¦ V ¦ VI It6 ¦ V | develops S1 | 0.04 |
| 73 | CL1 | G minor · PAC | i ¦ V6 ¦ i ¦ V ¦ i ¦ iv ¦ V7 ¦ i | develops P1 | 0.64 |
| 81 | CL2 | G minor · PAC | i6 viio6 ¦ i ¦ V6 ¦ i ¦ V6 V65 ¦ i iv ¦ V V7 ¦ i | develops IN1 | 0.37 |
| 89 | D1 | F minor · HC | i6 V64 ¦ i V6 ¦ i V43 ¦ i V6 ¦ i iv ¦ V i ¦ V i ¦ V | new | 0.27 |
| 97 | D2 | F minor · PAC | i6 V64 ¦ i V6 ¦ i v6 ¦ iv6 It6 ¦ V VI ¦ iv V ¦ V7 ¦ i | answers D1 | 0.42 |
| 105 | D3 | F minor · HC | i ¦ viio6 ¦ i [bIII:] II7 ¦ V V2 ¦ I6 I ¦ IV ¦ ii6 ¦ V | develops P1 | 0.52 |
| 113 | D4 | A♭ major · HC | I ¦ V ¦ V65 ¦ I ¦ V ¦ I ¦ ii6 ¦ V | develops D1 | 0.64 |
| 121 | D5 | A♭ major · HC | I ¦ V ¦ I ¦ V V2 ¦ I6 V6 ¦ I vi ¦ [vi:] i iv6 ¦ V | develops P1 | 0.66 |
| 129 | D6 | F minor · HC | i ¦ [v:] It6 ¦ V ¦ i6 viio6 ¦ i iio6 ¦ i6 V65 ¦ i iv7 ¦ V | develops P1 | 0.58 |
| 137 | D7 | C minor · HC | I7 iv ¦ V V2 ¦ i6 viio6 ¦ i viio6 ¦ i6 viio6 ¦ i V6 ¦ i It6 ¦ V | new | 0.37 |
| 145 | D8 | C minor · HC | i ¦ V43 ¦ i6 V65 ¦ i ¦ iv iv6 ¦ V ¦ iv6 iv ¦ V | develops IN2 | 0.4 |
| 153 | R1 | C minor · HC | i ¦ iv ¦ V ¦ i6 ¦ viio43 ¦ i6 ¦ Ger6 ¦ V | repeats P1 | – |
| 161 | R2 | C minor · PAC | i ¦ iv i6 ¦ viio6 ¦ i6 iio6 ¦ V ¦ Ger6 ¦ V ¦ i | repeats P2 | – |
| 169 | R3 | C minor · HC | i6 ¦ viio6 ¦ i ¦ V65 ¦ i ¦ V6 V43 ¦ i6 It6 ¦ V | repeats P3 | – |
| 177 | RT | C minor · HC | i ¦ V7 ¦ i ¦ iv i6 ¦ iio6 V ¦ iv6 It6 ¦ V Ger6 ¦ V | develops TR | 0.42 |
| 185 | RS1 | C minor · HC | i ¦ V43 ¦ i6 ¦ V2 ¦ i6 ¦ V43 ¦ i ¦ V | repeats S1 | – |
| 193 | RS2 | C minor · PAC | i ¦ V43 ¦ i6 ¦ V65 ¦ i ¦ iv ¦ V ¦ i | repeats S2 | – |
| 201 | RS3 | C minor · HC | i6 ¦ viio6 ¦ i6 ¦ V6 ¦ i iv ¦ V ¦ VI It6 ¦ V | repeats S3 | – |
| 209 | RC1 | C minor · PAC | i ¦ V6 ¦ i ¦ V ¦ i ¦ iv ¦ V7 ¦ i | repeats CL1 | – |
| 217 | RC2 | C minor · PAC | i6 viio6 ¦ i ¦ V6 ¦ i ¦ V6 V65 ¦ i iv ¦ V V7 ¦ i | repeats CL2 | – |
| 225 | D1' | F minor · HC | i6 V64 ¦ i V6 ¦ i V43 ¦ i V6 ¦ i iv ¦ V i ¦ V i ¦ V | repeats D1 | – |
| 233 | D2' | F minor · PAC | i6 V64 ¦ i V6 ¦ i v6 ¦ iv6 It6 ¦ V VI ¦ iv V ¦ V7 ¦ i | repeats D2 | – |
| 241 | D3' | F minor · HC | i ¦ viio6 ¦ i II7 ¦ V V2 ¦ I6 I ¦ IV ¦ ii6 ¦ V | repeats D3 | – |
| 249 | D4' | A♭ major · HC | I ¦ V ¦ V65 ¦ I ¦ V ¦ I ¦ ii6 ¦ V | repeats D4 | – |
| 257 | D5' | A♭ major · HC | I ¦ V ¦ I ¦ V V2 ¦ I6 V6 ¦ I vi ¦ i iv6 ¦ V | repeats D5 | – |
| 265 | D6' | F minor · HC | i ¦ It6 ¦ V ¦ i6 viio6 ¦ i iio6 ¦ i6 V65 ¦ i iv7 ¦ V | repeats D6 | – |
| 273 | D7' | C minor · HC | I7 iv ¦ V V2 ¦ i6 viio6 ¦ i viio6 ¦ i6 viio6 ¦ i V6 ¦ i It6 ¦ V | repeats D7 | – |
| 281 | D8' | C minor · HC | i ¦ V43 ¦ i6 V65 ¦ i ¦ iv iv6 ¦ V ¦ iv6 iv ¦ V | repeats D8 | – |
| 289 | R1' | C minor · HC | i ¦ iv ¦ V ¦ i6 ¦ viio43 ¦ i6 ¦ Ger6 ¦ V | repeats R1 | – |
| 297 | R2' | C minor · PAC | i ¦ iv i6 ¦ viio6 ¦ i6 iio6 ¦ V ¦ Ger6 ¦ V ¦ i | repeats R2 | – |
| 305 | R3' | C minor · HC | i6 ¦ viio6 ¦ i ¦ V65 ¦ i ¦ V6 V43 ¦ i6 It6 ¦ V | repeats R3 | – |
| 313 | RT' | C minor · HC | i ¦ V7 ¦ i ¦ iv i6 ¦ iio6 V ¦ iv6 It6 ¦ V Ger6 ¦ V | repeats RT | – |
| 321 | RS1' | C minor · HC | i ¦ V43 ¦ i6 ¦ V2 ¦ i6 ¦ V43 ¦ i ¦ V | repeats RS1 | – |
| 329 | RS2' | C minor · PAC | i ¦ V43 ¦ i6 ¦ V65 ¦ i ¦ iv ¦ V ¦ i | repeats RS2 | – |
| 337 | RS3' | C minor · HC | i6 ¦ viio6 ¦ i6 ¦ V6 ¦ i iv ¦ V ¦ VI It6 ¦ V | repeats RS3 | – |
| 345 | RC1' | C minor · PAC | i ¦ V6 ¦ i ¦ V ¦ i ¦ iv ¦ V7 ¦ i | repeats RC1 | – |
| 353 | RC2' | C minor · PAC | i6 viio6 ¦ i ¦ V6 ¦ i ¦ V6 V65 ¦ i iv ¦ V V7 ¦ i | repeats RC2 | – |
| 361 | Q1 | C minor · HC | i6 ¦ V65 ¦ i ¦ V7 ¦ VI iv ¦ V ¦ #ivo7 ¦ V | new | 0.86 |
| 369 | Q2 | C minor · PAC | i6 ¦ V65 ¦ i ¦ V65 ¦ i ¦ ii%65 ¦ V ¦ i | answers Q1 | 0.9 |
| 377 | Q1' | C minor · HC | i6 ¦ V65 ¦ i ¦ V7 ¦ VI iv ¦ V ¦ #ivo7 ¦ V | repeats Q1 | – |
| 385 | Q2' | C minor · PAC | i6 ¦ V65 ¦ i ¦ V65 ¦ i ¦ ii%65 ¦ V ¦ i | repeats Q2 | – |
| 393 | Q3 | C minor · HC | i i6 ¦ viio6 i ¦ V6 V ¦ viio43 i6 ¦ iio6 V ¦ iv It6 ¦ V #ivo64 ¦ V | develops P1 | 0.29 |
| 401 | Q4 | C minor · PAC | i ¦ V6 ¦ V65 ¦ i i6 ¦ iv V7 ¦ i ii%65 ¦ V V7 ¦ i | develops Q1 | 0.53 |
| 409 | Q5 | C minor · PAC | i ¦ V6 ¦ V ¦ i6 ¦ V43 ¦ i6 ¦ iio6 V ¦ i | answers Q4 | 0.84 |

</details>

## Honest limits

* The form, keys, lengths and dynamics are a plan I wrote from the Appassionata's score. Within each phrase the harmony planner and note model compose freely, and the critic picks the best of twelve drafts.
* Themes come back exactly (repeats, recapitulation) or as harmony with new notes (variations). What the models cannot yet do is develop a motif the way Beethoven does, by fragmenting and sequencing it with intent; "develops" here means the earlier phrase is in the model's context, so it tends to borrow its figures.
* One tempo per movement, plus a sudden speed-up for the Più allegro and Presto codas.
* Nobody has yet compared it blind against the real thing. Judge it by ear.
