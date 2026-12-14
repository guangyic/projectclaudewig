"""Align ASAP performances to their scores, note by note, and extract expressive features.

Features are only things we also know about a generated score, so a model trained here can
perform new music. For Beethoven sonatas the DCML phrase, chord and cadence annotations are
joined in through ASAP's bar map.
"""
from __future__ import annotations
import bisect
import json
from concurrent.futures import ProcessPoolExecutor
import mido
import numpy as np
from . import theory as T
from .corpus import RAW, CACHE, TPQ, load_all, Score

ASAP = RAW / "asap-dataset"
COMPOSERS = ("Beethoven", "Mozart", "Haydn", "Schubert", "Chopin", "Schumann")
FEATS = ["pitch", "left", "logdur", "ioi_next", "ioi_prev", "phase_sin", "phase_cos", "downbeat", "on_beat", "top", "bottom",
         "group", "d_prev", "d_next", "rest_after", "density", "melody_rel", "phrase_known", "phrase_from", "phrase_to",
         "phrase_pos", "cad_strong", "chord_change", "nonchord"]
TARGETS = ["vel", "dev", "art", "tempo", "ped", "lift"]


def read_midi(path):
    """Return notes [(on, off, pitch, vel, track)] and sustain events, in seconds."""
    m = mido.MidiFile(path)
    ev = []
    for ti, tr in enumerate(m.tracks):
        t = 0
        for msg in tr:
            t += msg.time
            ev.append((t, ti, msg))
    ev.sort(key=lambda e: (e[0], e[2].type != "set_tempo"))
    sec, last, us, on, notes, ped = 0.0, 0, 500000, {}, [], []
    for t, ti, msg in ev:
        sec += (t - last) * us / 1e6 / m.ticks_per_beat
        last = t
        if msg.type == "set_tempo":
            us = msg.tempo
        elif msg.type in ("note_on", "note_off"):
            k = (ti, msg.note)
            if k in on:
                o, v = on.pop(k)
                notes.append((o, sec, msg.note, v, ti))
            if msg.type == "note_on" and msg.velocity:
                on[k] = (sec, msg.velocity)
        elif msg.type == "control_change" and msg.control == 64:
            ped.append((sec, msg.value))
    return sorted(notes), ped


def score_features(on, dur, pitch, left, beat_len, bar_phase, bar_len, phrase=None, chord=None):
    """All times in beats-as-quarters. phrase: (known, from, to, pos, cad) rows; chord: (change, nonchord)."""
    n = len(on)
    f = np.zeros((n, len(FEATS)), np.float32)
    ix = {k: i for i, k in enumerate(FEATS)}
    uo = np.unique(on)
    gi = np.searchsorted(uo, on)
    nxt, prv = np.append(uo[1:], uo[-1] + 1)[gi], np.insert(uo[:-1], 0, uo[0] - 1)[gi]
    f[:, 0], f[:, 1] = (pitch - 64) / 20, left
    f[:, 2] = np.log2(np.maximum(dur, 1 / 16))
    f[:, 3], f[:, 4] = np.log2(np.clip(nxt - on, 1 / 16, 8)), np.log2(np.clip(on - prv, 1 / 16, 8))
    ph = bar_phase / bar_len
    f[:, 5], f[:, 6] = np.sin(2 * np.pi * ph), np.cos(2 * np.pi * ph)
    f[:, 7] = bar_phase < 1e-3
    f[:, 8] = np.abs(bar_phase / beat_len - np.round(bar_phase / beat_len)) < 1e-2
    top, bot, size = np.full(len(uo), -1.0), np.full(len(uo), 200.0), np.zeros(len(uo))
    np.maximum.at(top, gi, pitch)
    np.minimum.at(bot, gi, pitch)
    np.add.at(size, gi, 1)
    f[:, 9], f[:, 10], f[:, 11] = pitch == top[gi], pitch == bot[gi], np.log2(size[gi])
    for h in (0, 1):                                  # motion of each hand's outer line
        w = np.where(left == h)[0]
        if len(w) < 2:
            continue
        ho = np.unique(on[w])
        hi = np.searchsorted(ho, on[w])
        line = np.full(len(ho), -1.0 if h == 0 else 200.0)
        (np.maximum if h == 0 else np.minimum).at(line, hi, pitch[w])
        d = np.diff(line, prepend=line[0])
        f[w, 12], f[w, 13] = d[hi] / 12, np.append(d[1:], 0)[hi] / 12
        gap = np.append(np.diff(ho), 1)[hi] - dur[w]
        f[w, 14] = gap > 1 / 8
    cs = np.searchsorted(on, on + 1) - np.searchsorted(on, on - 1)
    f[:, 15] = np.log2(np.maximum(cs, 1)) - 2
    f[:, 16] = (top[gi] - pitch) / 24
    if phrase is not None:
        f[:, 17:22] = phrase
    if chord is not None:
        f[:, 22:24] = chord
    return f


def phrase_rows(s: Score, ticks):
    """Phrase and chord context of score positions (ticks) in an annotated Score."""
    st, co = [p.start for p in s.phrases], [c.on for c in s.chords]
    ph, ch = np.zeros((len(ticks), 5), np.float32), np.zeros(len(ticks), np.float32)
    for i, t in enumerate(ticks):
        j = bisect.bisect_right(st, t) - 1
        if j >= 0:
            p = s.phrases[j]
            end = p.end
            a, z = (t - p.start) / TPQ, (end - t) / TPQ
            ph[i] = (1, min(a, 16) / 8, max(-4, min(z, 16)) / 8, min(1.2, a / max(1, (end - p.start) / TPQ)), p.cadence in ("PAC", "IAC"))
        k = bisect.bisect_right(co, t) - 1
        ch[i] = k >= 0 and abs(co[k] - t) <= 1
    return ph, ch


def nonchord(s: Score, ticks, pitch):
    co = [c.on for c in s.chords]
    return np.array([0 if (k := bisect.bisect_right(co, t) - 1) < 0 else (int(p) % 12) not in s.chords[k].pcs
                     for t, p in zip(ticks, pitch)], np.float32)


_DCML = None


def extract(args):
    key, a = args
    global _DCML
    try:
        if _DCML is None:
            _DCML = {s.name: s for s in load_all(["beethoven_piano_sonatas"])}
        folder = ASAP / key.rsplit("/", 1)[0]
        sn, _ = read_midi(folder / "midi_score.mid")
        pn, ped = read_midi(ASAP / key)
        sb, pb = np.array(a["midi_score_beats"]), np.array(a["performance_beats"])
        if len(sb) != len(pb) or len(sb) < 24 or not sn or not pn:
            return None
        sdb = np.array(a["midi_score_downbeats"])
        sn, pn = np.array(sn), np.array(pn)
        keep = (sn[:, 0] >= sb[0] - 1e-3) & (sn[:, 0] < sb[-1])
        sn = sn[keep]
        beat = np.interp(sn[:, 0], sb, np.arange(len(sb)))
        beat = np.round(beat * 48) / 48
        # quarter notes per beat, from the notated time signatures
        ts = sorted((float(t), v) for t, v in a["midi_score_time_signatures"].items())
        qpb = []
        for t in sb:
            cur = [v for tt, v in ts if tt <= t + 1e-3] or [ts[0][1]]
            num, den = map(int, cur[-1][0].split("/"))
            qpb.append((num * 4 / den) / cur[-1][1])
        qpb = np.array(qpb)
        qpos = np.concatenate([[0], np.cumsum(qpb[:-1])])
        q = np.interp(beat, np.arange(len(sb)), qpos)
        pt = np.interp(beat, np.arange(len(pb)), pb)  # expected performance time
        # greedy nearest match per pitch
        match = np.full(len(sn), -1)
        by = {p: np.where(pn[:, 2] == p)[0] for p in np.unique(pn[:, 2])}
        used = set()
        for i in np.argsort(sn[:, 0], kind="stable"):
            c = by.get(sn[i, 2])
            if c is None:
                continue
            j = np.searchsorted(pn[c, 0], pt[i])
            opts = [(abs(pn[c[k], 0] - pt[i]), c[k]) for k in range(max(0, j - 2), min(len(c), j + 2)) if c[k] not in used]
            if opts and min(opts)[0] < 0.35:
                match[i] = min(opts)[1]
                used.add(match[i])
        ok = match >= 0
        if ok.mean() < 0.8:
            return None
        bp = np.diff(pb, append=2 * pb[-1] - pb[-2]) / qpb        # seconds per quarter, by beat
        bp = np.clip(bp, 0.08, 6)
        lt = np.log2(bp)
        lt = np.convolve(np.pad(lt, 1, "edge"), [0.2, 0.6, 0.2], "valid")
        bi = np.minimum(beat.astype(int), len(sb) - 1)
        db = np.interp(sdb, sb, qpos)
        bj = np.clip(np.searchsorted(db, q + 1e-3) - 1, 0, None)
        blen = np.append(np.diff(db), 4.0)[bj]
        blen = np.where(blen <= 0, 4, blen)
        phase = np.clip(q - db[bj], 0, None)
        qdur = np.maximum(1 / 24, (np.interp(sn[:, 1], sb, qpos) - np.interp(sn[:, 0], sb, qpos)))
        left = (sn[:, 4] > sn[:, 4].min()).astype(int)
        phrase = chord = None
        parts = key.split("/")
        if "Sonatas" in key or "sonatas" in key:
            m = parts[-2].split("_")[0].split("-")
            s = _DCML.get(f"{int(m[0]):02d}-{m[1]}")
            mp = a.get("downbeats_score_map")
            if s and isinstance(mp, list) and len(mp) >= len(db):
                full = [b for b in s.bars]
                off = 1 if full[0].on < 0 else 0
                tick = []
                for j, ph in zip(bj, phase):
                    v = mp[j]
                    v = int(str(v).split("-")[0]) if not isinstance(v, int) else v
                    b = full[min(v - 1 + off * 0, len(full) - 1)]
                    tick.append(b.on + round(ph * TPQ))
                # accept the join only if the pitches really are the same music
                have = {(n.on, n.pitch) for n in s.notes}
                best = None
                for d in (-1, 0, 1):
                    tk = [full[min(max(0, bisect.bisect_right([b.on for b in full], t) - 1 + d), len(full) - 1)].on + round(ph * TPQ) for t, ph in zip(tick, phase)]
                    r = np.mean([(t, int(p)) in have for t, p in zip(tk, sn[:, 2])])
                    if best is None or r > best[0]:
                        best = (r, tk)
                if best[0] > 0.7:
                    phrase, change = phrase_rows(s, best[1])
                    chord = np.stack([change, nonchord(s, best[1], sn[:, 2])], 1)
        f = score_features(q, qdur, sn[:, 2], left, qpb[bi], phase, blen, phrase, chord)
        M = match.clip(0)
        med = np.median(lt)
        tgt = np.zeros((len(sn), 6), np.float32)
        tgt[:, 0] = (pn[M, 3] - 64) / 20
        tgt[:, 1] = np.clip((pn[M, 0] - pt) / 0.05, -5, 5)
        tgt[:, 2] = np.clip(np.log2(np.maximum(pn[M, 1] - pn[M, 0], .02) / np.maximum(qdur * bp[bi], .02)), -3, 2)
        tgt[:, 3] = np.clip((lt[bi] - med) * 4, -5, 5)
        if ped:
            pt_, pv = np.array(ped).T
            at = lambda t: np.where(t < pt_[0], 0, pv[np.clip(np.searchsorted(pt_, t, "right") - 1, 0, None)])
            on_t = pn[M, 0]
            tgt[:, 4] = at(on_t + 0.12) > 50
            tgt[:, 5] = np.min([at(on_t + d) for d in (-0.06, -0.02, 0.02, 0.06, 0.10)], 0) < 30
        o = np.lexsort((sn[:, 2], q))
        return dict(key=key, composer=parts[0], x=f[o], y=tgt[o], ok=ok[o], med=float(med), q=q[o].astype(np.float32),
                    pedal=bool(len(ped) > 50), joined=phrase is not None, matched=float(ok.mean()))
    except Exception as e:
        return f"{key}: {e!r}"


def main():
    import pickle
    ann = json.load(open(ASAP / "asap_annotations.json"))
    jobs = [(k, a) for k, a in ann.items() if k.startswith(COMPOSERS) and a.get("score_and_performance_aligned")]
    with ProcessPoolExecutor(6) as ex:
        r = list(ex.map(extract, jobs, chunksize=4))
    good = [x for x in r if isinstance(x, dict)]
    err = [x for x in r if isinstance(x, str)]
    print(len(jobs), "performances,", len(good), "aligned,", sum(g["joined"] for g in good), "joined to annotations,",
          sum(len(g["x"]) for g in good), "notes; mean match", np.mean([g["matched"] for g in good]), "errors", len(err), err[:3])
    (CACHE / "performances.pkl").write_bytes(pickle.dumps(good))


if __name__ == "__main__":
    main()
