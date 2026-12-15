"""Compose, choose, perform and record the full three-movement sonata (claudewig/grand.py).

  .venv/bin/python scripts/grand_sonata.py compose 1 7     # movement 1, seed 7; resumes if interrupted
  .venv/bin/python scripts/grand_sonata.py run 3 c          # every movement x 3 seeds, in parallel
  .venv/bin/python scripts/grand_sonata.py finish c         # keep each movement's best seed, perform, record
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(v, "1")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
from claudewig import theory as T  # noqa: E402
from claudewig.grand import SONATA  # noqa: E402  (registers the forms)
from claudewig.compose import Composer, dump_state, load_state, to_score  # noqa: E402

WORK = ROOT / "runs/grand"
OUT = ROOT / "output/grand_sonata"
PERIOD = "middle"


def home(key, mv):
    tonic, mode = T.parse_note(key)
    rel = SONATA[mv - 1][3]
    return (tonic + rel[0]) % 12, rel[1], tonic


def compose(mv, seed, key="c", drafts=12):
    form, meter, bpm, _, title = SONATA[mv - 1]
    tonic, mode, sonata_tonic = home(key, mv)
    WORK.mkdir(parents=True, exist_ok=True)
    f = WORK / f"m{mv}_s{seed}.json"
    comp = Composer(seed=seed, drafts=drafts, period=PERIOD)
    if f.exists():
        state = load_state(json.loads(f.read_text()))
    else:
        state = Composer.start(form, tonic, mode, meter, 1.0, title)
        if mv == 2:
            state["attacca"] = (sonata_tonic + 11) % 12
    t0 = time.time()
    while True:
        try:
            done = comp.step(state, verbose=True)
        except RuntimeError as e:                 # a phrase the critic could not accept: a fresh seed for it
            print("retry:", e, flush=True)
            comp.seed += 1000
            continue
        f.write_text(json.dumps(dump_state(state)))
        written = [p.critic["score"] for p in state["done"] if "score" in p.critic]
        print(f"[m{mv} s{seed}] {len(state['done'])}/{len(state['specs'])} phrases, mean critic {np.mean(written):.2f}, "
              f"{(time.time() - t0) / 60:.1f} min", flush=True)
        if done:
            return str(f)


def _job(a):
    return compose(*a)


def quality(state):
    sc = [p.critic["score"] for p in state["done"] if "score" in p.critic]
    return float(np.mean(sc) + 0.5 * np.min(sc)), float(np.mean(sc)), float(np.min(sc))


def finish(key="c", style=None):
    from claudewig.export import piano_roll, write_midi, write_musicxml
    from claudewig.perform import Performer
    from claudewig.piano import render
    from claudewig.corpus import TPQ
    OUT.mkdir(parents=True, exist_ok=True)
    perf = Performer()
    style = style if style is not None else int(perf.pianists()[0])
    tonic0, mode0 = T.parse_note(key)
    name = f"Sonata in {T.key_name(tonic0, mode0)}"
    allnotes, allped, movements, offset = [], [], [], 0.0
    for mv, (form, meter, bpm, _, title) in enumerate(SONATA, 1):
        cands = []
        for f in sorted(WORK.glob(f"m{mv}_s*.json")):
            st = load_state(json.loads(f.read_text()))
            if len(st["done"]) == len(st["specs"]):
                cands.append((quality(st), f, st))
        if not cands:
            raise SystemExit(f"movement {mv} has no finished candidate yet")
        cands.sort(key=lambda c: -c[0][0])
        (q, mean, worst), f, state = cands[0]
        seed = int(f.stem.split("_s")[1])
        print(f"movement {mv}: {f.name} (mean critic {mean:.2f}, worst {worst:.2f}) from {len(cands)} candidates", flush=True)
        comp = Composer(seed=seed, drafts=1, period=PERIOD)
        comp.step(state)                          # sets the bar; nothing left to write
        s, ph = comp.finish(state)
        s.name = title
        L = s.bars[0].length
        spans, secs, rows, t = [], [], [], 0
        for p, q_ in zip(s.phrases, ph):
            n = len(q_.notes) * L
            spans.append((t, t + n, *q_.spec.dyn))
            if q_.spec.section:
                secs.append((t, q_.spec.section))
            rows.append(dict(name=q_.spec.name, bar=t // L + 1, bars=len(q_.notes), key=list(q_.spec.key),
                             key_name=T.key_name((state["tonic"] + q_.spec.key[0]) % 12, q_.spec.key[1]),
                             cadence=q_.cad, section=q_.spec.section, harmony=q_.roman, critic=q_.critic,
                             copy=q_.spec.copy, opening=q_.spec.opening, theme=q_.spec.theme, vary=q_.spec.vary,
                             tempo=q_.spec.tempo, start_tick=t))
            t += n
        notes, pedal, t_beat, _ = perf.play(s, bpm, style, spans, seed)
        # a faster coda: from the first phrase marked with a tempo change, time runs quicker
        beat = 1.5 if s.bars[0].num % 3 == 0 and s.bars[0].num > 3 else 4 / s.bars[0].den
        bt = int(round(beat * TPQ))
        when = lambda tick: float(np.interp(tick / bt, np.arange(len(t_beat)), t_beat))
        fast = [r for r in rows if r["tempo"] != 1.0]
        if fast:
            t0, k = when(fast[0]["start_tick"]), fast[0]["tempo"]
            w = lambda x: x if x <= t0 else t0 + (x - t0) / k
            notes = [(w(a), w(b), p, v) for a, b, p, v in notes]
            pedal = [(w(a), v) for a, v in pedal]
        else:
            w = lambda x: x
        for r in rows:
            r["seconds"] = round(w(when(r["start_tick"])), 2)
        stem = f"{mv}_{form.split('_')[1]}"
        write_midi(notes, pedal, OUT / f"{stem}.mid")
        write_musicxml(s, OUT / f"{stem}.musicxml", f"{name}: {title}", secs, bpm)
        piano_roll(s, OUT / f"{stem}.png", f"{name}: {title}", secs)
        render(notes, pedal, OUT / f"{stem}.wav")
        length = max(b for _, b, _, _ in notes)
        movements.append(dict(number=mv, title=title, form=form, meter=meter, bpm=bpm, seed=seed,
                              tonic=state["tonic"], mode=state["mode"], key=T.key_name(state["tonic"], state["mode"]),
                              bars=len(s.bars), seconds=round(length, 1), start=round(offset, 1),
                              critic=dict(mean=round(mean, 2), worst=round(worst, 2), candidates=len(cands)),
                              phrases=rows, chords=[[c.on, c.tonic, c.mode, c.root, c.ctype, c.bass] for c in s.chords],
                              notes=[[round(a, 3), round(b, 3), p, v] for a, b, p, v in notes]))
        gap = 0.4 if mv == 2 else 7.0              # attacca into the finale
        allnotes += [(a + offset, b + offset, p, v) for a, b, p, v in notes]
        allped += [(a + offset, v) for a, v in pedal]
        offset += length + gap
    write_midi(allnotes, allped, OUT / "sonata.mid")
    meta = dict(title=name, period=PERIOD, pianist_style=style, seconds=round(offset, 1), movements=movements)
    (OUT / "sonata.json").write_text(json.dumps(meta))
    # one recording: the movements joined, with the attacca kept tight
    import wave
    frames, rate = [], None
    for i, m in enumerate(movements):
        with wave.open(str(OUT / f"{m['number']}_{m['form'].split('_')[1]}.wav")) as wv:
            rate, ch, sw = wv.getframerate(), wv.getnchannels(), wv.getsampwidth()
            x = np.frombuffer(wv.readframes(wv.getnframes()), np.int16).reshape(-1, ch)
        if i + 1 < len(movements):                  # cut the reverb tail to the gap, then pad
            nxt = movements[i + 1]["start"] - m["start"]
            x = x[: int(nxt * rate)]
            x = np.concatenate([x, np.zeros((int(nxt * rate) - len(x), ch), np.int16)])
        frames.append(x)
    with wave.open(str(OUT / "sonata.wav"), "wb") as wv:
        wv.setnchannels(ch), wv.setsampwidth(sw), wv.setframerate(rate)
        wv.writeframes(np.concatenate(frames).tobytes())
    for f in ["sonata"] + [f"{m['number']}_{m['form'].split('_')[1]}" for m in movements]:
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "160000", str(OUT / f"{f}.wav"), str(OUT / f"{f}.m4a")], check=True)
    print(f"{name}: {offset / 60:.1f} minutes ->", OUT, flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "compose":
        compose(int(sys.argv[2]), int(sys.argv[3]), *(sys.argv[4:5] or ["c"]))
    elif cmd == "run":
        n, key = int(sys.argv[2]), (sys.argv[3:4] or ["c"])[0]
        jobs = [(mv, seed, key) for mv in (1, 3, 2) for seed in range(1, n + 1)]
        with Pool(len(jobs)) as pool:
            for r in pool.imap_unordered(_job, jobs):
                print("finished", r, flush=True)
    elif cmd == "finish":
        finish(*(sys.argv[2:3] or ["c"]))
