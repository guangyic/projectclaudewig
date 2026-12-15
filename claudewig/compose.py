"""Compose a movement: form -> phrases -> harmony -> notes, with a theory critic choosing between drafts."""
from __future__ import annotations
import bisect
import copy
from dataclasses import asdict, dataclass, field
import json
import math
import random
import time
import numpy as np
from . import theory as T
from .analysis import note_stats
from .corpus import Bar, Chord, Note, Phrase, Score, TPQ
from .norms import measure, oddness, sonatas, surface, textures
from .npmodel import ASSETS, NPTransformer
from .planner import PlanChord, Planner, describe
from .tokens import (BAR_ID, ID, NPH, PERIODS, RATES, V, VOCAB, bar_header, chord_tokens, encode, note_tokens)


# ---------------------------------------------------------------- form
@dataclass
class Spec:
    """One phrase of the form. `copy` restates an earlier phrase; `opening` reuses only its first bars."""
    name: str
    bars: int = 4
    key: tuple[int, int] = (0, 0)            # semitones above home tonic, mode
    cad: str = "PAC"
    to: tuple[int, int] | None = None        # destination key, relative to home
    busy: float = 3                          # attacks per quarter note, both hands added
    dyn: tuple[int, int] = (0, 0)            # velocity offset at start and end
    copy: str | None = None
    shift: int = 0
    opening: str | None = None
    theme: str | None = None                 # phrase kept in view as motivic material
    tonic_start: bool = True
    section: str = ""
    vary: str | None = None                  # a variation: keep this phrase's harmony, write new notes over it
    tempo: float = 1.0                       # tempo relative to the movement's (a Più allegro or Presto coda)


def sonata(mode, d=1.0):
    h = (0, mode)
    S = (7, 0) if mode == 0 else (3, 0)
    down = -7 if mode == 0 else -3
    dev = (9, 1) if mode == 0 else (5, 1)
    dv2 = (2, 1) if mode == 0 else (8, 0)
    return [
        Spec("P1", 4, h, "HC", busy=2.8 * d, dyn=(-8, -4), section="Exposition: first theme"),
        Spec("P2", 4, h, "PAC", busy=3 * d, dyn=(-4, 4), opening="P1"),
        Spec("TR", 8, h, "HC", to=S, busy=4.6 * d, dyn=(4, 12), theme="P1", section="Transition"),
        Spec("S1", 4, S, "HC", busy=3 * d, dyn=(-12, -8), section="Second theme"),
        Spec("S2", 4, S, "PAC", busy=3 * d, dyn=(-10, -2), opening="S1"),
        Spec("S3", 8, S, "PAC", busy=5 * d, dyn=(-2, 10), theme="S1"),
        Spec("CL", 4, S, "PAC", busy=5 * d, dyn=(10, 4), section="Closing theme"),
        Spec("D1", 4, dev, "HC", copy="P1", shift=dev[0] if dev[0] < 7 else dev[0] - 12, dyn=(-12, -8), section="Development"),
        Spec("D2", 8, dev, "HC", to=dv2, busy=4.6 * d, dyn=(-6, 8), theme="P1", tonic_start=False),
        Spec("D3", 8, dv2, "HC", to=h, busy=5.5 * d, dyn=(4, 14), theme="P1", tonic_start=False),
        Spec("R1", 4, h, copy="P1", dyn=(-2, 0), section="Recapitulation: first theme"),
        Spec("R2", 4, h, copy="P2", dyn=(0, 6)),
        Spec("RT", 8, h, "HC", busy=4.8 * d, dyn=(4, 10), theme="TR", section="Transition, now staying home"),
        Spec("RS1", 4, h, copy="S1", shift=down, dyn=(-12, -8), section="Second theme in the home key"),
        Spec("RS2", 4, h, copy="S2", shift=down, dyn=(-10, -2)),
        Spec("RS3", 8, h, copy="S3", shift=down, dyn=(-2, 10)),
        Spec("CODA", 8, h, "PAC", busy=5.5 * d, dyn=(8, 14), theme="P1", section="Coda"),
    ]


def adagio(mode, d=1.0):
    h = (0, mode)
    B = (9, 1) if mode == 0 else (3, 0)
    return [
        Spec("A1", 4, h, "HC", busy=3.2 * d, dyn=(-12, -8), section="Song"),
        Spec("A2", 4, h, "PAC", busy=3.4 * d, dyn=(-8, -10), opening="A1"),
        Spec("B1", 4, B, "HC", busy=5 * d, dyn=(-6, 2), section="Middle section"),
        Spec("B2", 4, B, "PAC", busy=5.5 * d, dyn=(2, 8), opening="B1"),
        Spec("B3", 4, B, "HC", to=h, busy=4.5 * d, dyn=(4, -8), theme="B1", tonic_start=False),
        Spec("A3", 4, h, copy="A1", dyn=(-12, -6), section="Song returns"),
        Spec("A4", 4, h, copy="A2", dyn=(-6, -4)),
        Spec("CODA", 4, h, "PAC", busy=3.2 * d, dyn=(-8, -18), theme="A1", section="Coda"),
    ]


def minuet(mode, d=1.0):
    h = (0, mode)
    S = (7, 0) if mode == 0 else (3, 0)
    Tr = (5, 0) if mode == 0 else (0, 0)
    return [
        Spec("A1", 8, h, "PAC", to=S, busy=2.5 * d, dyn=(-6, 2), section="Minuet"),
        Spec("B1", 8, S, "HC", to=h, busy=2.8 * d, dyn=(-8, 4), theme="A1", tonic_start=False),
        Spec("A2", 8, h, "PAC", busy=2.7 * d, dyn=(2, 8), opening="A1"),
        Spec("T1", 8, Tr, "HC", busy=3.6 * d, dyn=(-14, -10), section="Trio"),
        Spec("T2", 8, Tr, "PAC", busy=3.6 * d, dyn=(-10, -6), opening="T1"),
        Spec("A3", 8, h, copy="A1", dyn=(-6, 2), section="Minuet returns"),
        Spec("B2", 8, S, copy="B1", dyn=(-8, 4)),
        Spec("A4", 8, h, copy="A2", dyn=(2, 10)),
    ]


FORMS = {"sonata": (sonata, "4/4", 132), "adagio": (adagio, "3/4", 50), "minuet": (minuet, "3/4", 126)}

# What each period's first, second and third movements are like. The note model and planner learn the
# period's language from its own sonatas; these presets set the frame: form, meter, tempo, energy.
MOVEMENTS = {
    "early": {1: ("sonata", "4/4", 132, 1.0, "Allegro"), 2: ("adagio", "3/4", 50, 1.0, "Adagio"),
              3: ("minuet", "3/4", 126, 1.0, "Menuetto")},
    "middle": {1: ("sonata", "4/4", 144, 1.15, "Allegro con brio"), 2: ("adagio", "2/4", 54, 1.1, "Andante con moto"),
               3: ("minuet", "3/4", 168, 1.15, "Scherzo: Allegro vivace")},
    "late": {1: ("sonata", "3/4", 112, 0.9, "Moderato cantabile, molto espressivo"),
             2: ("adagio", "3/4", 44, 0.95, "Adagio, ma non troppo"), 3: ("minuet", "2/4", 152, 1.1, "Allegro molto")},
}
MAX_SECONDS = 300


def movement(period, number):
    form, meter, bpm, energy, tempo = MOVEMENTS[period][number]
    return dict(form=form, meter=meter, bpm=bpm, energy=energy, tempo=tempo)


def seconds(form, meter, bpm, energy=1.0):
    num, den = map(int, meter.split("/"))
    bars = sum(sp.bars for sp in FORMS[form][0](0, energy))
    return bars * num * 4 / den / bpm * 60 * 1.08          # rubato and the final ritardando


def style_assets(path=ASSETS / "style.json"):
    """Per period: surface norms, phrase textures and how surprising real music is to the model.
    Needs the training data; the result ships with the web service."""
    net = NPTransformer(ASSETS / "notes.npz")
    keep = np.array([t.split("_")[0] in ("PITCH", "DUR", "POS", "BAR") for t in VOCAB])
    out = {}
    for period in PERIODS:
        lps = []
        for s in [x for x in sonatas(period) if x.corpus == "beethoven_piano_sonatas" or period == "late"][::3]:
            t, bars = encode(s)
            a = bars[len(bars) // 3]
            x = np.array(t[:2] + t[a:a + 640])
            lo = net(x[None, :-1])[0]
            lo = lo - lo.max(-1, keepdims=True)
            lp = (lo - np.log(np.exp(lo).sum(-1, keepdims=True)))[np.arange(len(x) - 1), x[1:]][300:]
            lps.append(float(lp[keep[x[301:]]].mean()))
        out[period] = dict(norms=measure(period), textures=textures(period), typical=[float(np.mean(lps)), float(np.std(lps))])
        print(period, len(out[period]["textures"]), "phrase textures; typical log-prob", out[period]["typical"], flush=True)
    path.write_text(json.dumps(out))
    return out


# ---------------------------------------------------------------- material
@dataclass
class PhraseOut:
    spec: Spec
    chords: list[list[Chord]]                # per bar, onsets relative to the bar
    notes: list[list[Note]]
    rates: list[tuple[int, int]]             # activity bucket of each hand, per bar
    cad: str
    roman: str = ""
    critic: dict = field(default_factory=dict)


def transpose_phrase(p: PhraseOut, k: int, home: int, to_mode: int) -> PhraseOut:
    """Restate a phrase k semitones away, recasting major material in minor (or back) if needed."""
    q = copy.deepcopy(p)
    src = p.spec.key
    new_tonic = (home + src[0] + k) % 12
    conv = {}
    if src[1] == 0 and to_mode == 1:
        conv = {4: 3, 9: 8}                  # keep the leading tone
    elif src[1] == 1 and to_mode == 0:
        conv = {3: 4, 8: 9, 10: 11}
    top = max((n.pitch for b in p.notes for n in b), default=60) + k
    low = min((n.pitch for b in p.notes for n in b), default=60) + k
    k += -12 if top > 98 else 12 if low < 24 else 0
    for b in q.notes:
        for n in b:
            n.pitch += k
            d = (n.pitch - new_tonic) % 12
            n.pitch += conv.get(d, d) - d
    for b in q.chords:
        for c in b:
            mv = lambda pc: (pc + k) % 12
            c.tonic, c.root, c.bass = mv(c.tonic), mv(c.root), mv(c.bass)
            if conv and c.tonic == new_tonic and c.mode == src[1]:
                pcs = []
                for t in (c.root + i for i in T.CHORD_TYPES[c.ctype]):
                    d = (t - new_tonic) % 12
                    pcs.append((new_tonic + conv.get(d, d)) % 12)
                d = (c.bass - new_tonic) % 12
                c.bass, c.mode = (new_tonic + conv.get(d, d)) % 12, to_mode
                shape = tuple((x - pcs[0]) % 12 for x in pcs)
                hit = [t for t, s in T.CHORD_TYPES.items() if s == shape]
                if hit:
                    c.root, c.ctype = pcs[0], hit[0]
    return q


class Composer:
    def __init__(self, notes_path=None, seed=0, drafts=12, temp=0.95, theory=True, period="middle", planner=None):
        self.net = NPTransformer(notes_path or ASSETS / "notes.npz")
        self.plan = planner or Planner()
        self.timing = {"plan": 0.0, "draft": 0.0, "judge": 0.0}
        self.drafts, self.temp, self.theory, self.period, self.seed = drafts, temp, theory, period, seed
        f = ASSETS / "style.json"
        st = (json.loads(f.read_text()) if f.exists() else style_assets())[period]
        self.textures, self.norms, self.typical = st["textures"], st["norms"], tuple(st["typical"])
        kinds = [t.split("_")[0] for t in VOCAB]
        self.is_pitch = np.array([k == "PITCH" for k in kinds])
        self.is_dur = np.array([k == "DUR" for k in kinds])
        self.is_pos = np.array([k == "POS" for k in kinds])
        self.pitch = np.array([int(t.split("_")[2]) if k == "PITCH" else -1 for t, k in zip(VOCAB, kinds)])
        self.hand = np.array([int(t.split("_")[1]) if k == "PITCH" else -1 for t, k in zip(VOCAB, kinds)])
        self.pos = np.array([int(t.split("_")[1]) if k == "POS" else -1 for t, k in zip(VOCAB, kinds)])
        self.order = np.where(self.is_pitch, np.where(self.hand == 1, self.pitch, self.pitch + 200), -1)

    def texture(self, bars, busy, cad):
        """Borrow the rhythmic profile (not the notes) of a real phrase of this length and energy."""
        m = f"{self.bar.num}/{self.bar.den}"
        pool = [t for t in self.textures if len(t["rates"]) == bars]
        same = [t for t in pool if t["meter"] == m or (m == "4/4" and t["meter"] == "2/2")]
        pool = same if len(same) >= 12 else pool
        cost = lambda t: abs(math.log(t["busy"] / busy)) + 0.15 * (t["cad"] != cad) + random.random() * 0.15
        return [tuple(r) for r in random.choice(sorted(pool, key=cost)[:6])["rates"]]

    # ---- token-level generation
    def context(self, done: list[PhraseOut], theme: PhraseOut | None, budget=560):
        """BOS + style + (theme the phrase should develop) + as much of the recent past as fits."""
        def enc(p):
            rows = []
            for b in range(len(p.notes)):
                rows.append(self.bar_tokens(p, b))
            return rows
        recent = [r for p in done for r in enc(p)]
        th = [t for r in (enc(theme)[:4] if theme else []) for t in r]
        out, size = [], len(th)
        for r in reversed(recent):
            if size + len(r) > budget:
                break
            out.insert(0, r)
            size += len(r)
        return [ID["BOS"], ID[f"COMP_beethoven_{self.period}"]] + th + [t for r in out for t in r]

    def bar_tokens(self, p, b, header=None):
        n = len(p.notes)
        t = header or bar_header(self.bar, n - 1 - b, p.cad, p.rates[b])
        ev = {}
        for c in p.chords[b]:
            ev.setdefault(c.on, [None, []])[0] = c
        for x in p.notes[b]:
            ev.setdefault(x.on, [None, []])[1].append(x)
        for pos in sorted(ev):
            c, ns = ev[pos]
            t = t + [ID[f"POS_{pos}"]] + (chord_tokens(c) if c else [])
            for x in sorted(ns, key=lambda n: (-n.hand, n.pitch)):
                t = t + note_tokens(x)
        return t

    def draft(self, ctx, chords, rates, cad, given):
        """Write n drafts of a phrase over fixed harmony. `given` bars are restated verbatim."""
        N, bars, L = self.drafts, len(chords), self.bar.length
        hist = list(ctx)
        shell = PhraseOut(None, chords, [list(g) for g in given] + [[] for _ in range(bars - len(given))], rates, cad)
        for b in range(len(given)):
            hist += self.bar_tokens(shell, b)
        st = [dict(bar=len(given) - 1, pos=-1, pend=[], q=[], notes=copy.deepcopy(shell.notes), last=None, cur=None, n=[0, 0],
                   lohi=[None, None], chord=None, end=False, lp=0.0, k=0, order=-1, fresh=False) for _ in range(N)]

        def next_bar(s):
            s["bar"] += 1
            if s["bar"] >= bars:
                s["end"] = True
                return
            b = s["bar"]
            s["q"] = bar_header(self.bar, bars - 1 - b, cad, rates[b])
            s["pend"], s["pos"] = list(chords[b]), -1
            if s["pend"] and s["pend"][0].on == 0:
                push_chord(s)

        def push_chord(s):
            c = s["pend"].pop(0)
            s["q"] += [ID[f"POS_{c.on}"]] + chord_tokens(c)
            open_pos(s, c.on)
            s["chord"], s["fresh"], s["must"] = c, True, False

        def open_pos(s, p):
            s["pos"], s["order"], s["n"], s["lohi"], s["fresh"], s["must"] = p, -1, [0, 0], [None, None], False, True

        for s in st:
            s["must"] = False
            next_bar(s)
        x = np.array([hist] * N)
        caches = [[] for _ in range(self.net.n)]
        at = 0
        room = self.net.ctx + 400                       # rotary positions extrapolate a little past training length
        while not all(s["end"] for s in st) and at + x.shape[1] < room:
            lo = self.net(x, caches, at)[:, -1]
            at += x.shape[1]
            need = [i for i, s in enumerate(st) if not s["end"] and not s["q"]]
            nxt = [0] * N
            if need:
                raw = lo[need]
                for r, i in zip(raw, need):
                    nxt[i] = self.choose(r, st[i], L, push_chord, open_pos, next_bar, bars)
            for i, s in enumerate(st):
                if s["q"]:
                    nxt[i] = s["q"].pop(0)
                elif s["end"]:
                    nxt[i] = ID["BAR"]
            x = np.array(nxt)[:, None]
        return [(release(s["notes"], chords, L), s["lp"] / max(1, s["k"])) for s in st if s["end"]]

    def choose(self, r, s, L, push_chord, open_pos, next_bar, bars):
        """Sample one token under the grammar, steering pitch towards the planned harmony."""
        mask = np.zeros(V, bool)
        if s["cur"] is not None:
            mask = self.is_dur
        else:
            mask = self.is_pitch & (self.order > s["order"])
            for h in (0, 1):
                if s["n"][h] >= 4:
                    mask &= self.hand != h
                if s["lohi"][h] is not None:            # what one hand can actually reach
                    mask &= (self.hand != h) | (self.pitch - s["lohi"][h] <= 14)
            if not s["must"]:
                mask = mask | (self.is_pos & (self.pos > s["pos"]) & (self.pos < L))
                mask[BAR_ID] = True
        bias = np.zeros(V)
        c = s["chord"]
        if self.theory and c is not None and s["cur"] is None:
            pc = self.pitch % 12
            good = np.isin(pc, list(c.pcs))
            ok = good | np.isin(pc, list(T.scale_pcs(c.tonic, c.mode)))
            strong = s["pos"] % TPQ == 0
            bias += self.is_pitch * np.where(good, 0.5 if strong else 0.2, np.where(ok, 0.0, -1.2))
            if s["fresh"] and s["order"] < 0:
                bias += self.is_pitch * (self.hand == 1) * (pc == c.bass) * 1.8
            if s["bar"] == bars - 1 and not s["pend"] and s["pos"] >= c.on:
                bias[BAR_ID] += 0.7                      # phrases breathe after the cadence
        z = np.where(mask, (r + bias) / self.temp, -1e9)
        p = np.exp(z - z.max())
        p /= p.sum()
        o = np.argsort(-p)
        cut = np.searchsorted(np.cumsum(p[o]), 0.95) + 1
        keep = o[:cut]
        t = int(np.random.choice(keep, p=p[keep] / p[keep].sum()))
        lr = r - r.max()
        s["lp"] += float(lr[t] - np.log(np.exp(lr).sum()))
        s["k"] += 1
        if self.is_dur[t]:
            h, pit = s["cur"]
            s["notes"][s["bar"]].append(Note(s["pos"], int(VOCAB[t].split("_")[1]), pit, h))
            s["cur"], s["must"] = None, False
        elif self.is_pitch[t]:
            h, pit = int(self.hand[t]), int(self.pitch[t])
            s["cur"], s["order"] = (h, pit), int(self.order[t])
            s["n"][h] += 1
            if s["lohi"][h] is None:
                s["lohi"][h] = pit
        elif self.is_pos[t]:
            p_ = int(self.pos[t])
            if s["pend"] and s["pend"][0].on <= p_:
                push_chord(s)
                return s["q"].pop(0)
            open_pos(s, p_)
        elif t == BAR_ID:
            if s["pend"]:
                push_chord(s)
            else:
                next_bar(s)
                if s["end"]:
                    return t
            return s["q"].pop(0)
        return t

    # ---- judgement
    def judge(self, notes, chords, cad, lp, tonic, mode):
        """Score a draft on the model's own confidence plus how it behaves against Beethoven's norms."""
        s = to_score([PhraseOut(None, chords, notes, [], cad)], self.bar, (tonic, mode))
        if len(s.notes) < 2 * len(notes):
            return -99, {}
        m = note_stats(s)
        g = lambda k, d: m.get(k, d)
        pen = {
            "strong-beat harmony": 5 * max(0, 0.90 - g("chord_tone_strong", .9)),
            "bass follows plan": 2 * max(0, 0.85 - g("bass_matches", .85)),
            "unresolved dissonance": 1.5 * max(0, 0.80 - g("dissonance_resolved_by_step", .8)),
            "parallel 5ths/8ves": 2 * max(0, g("parallel_5_8", 0) - 0.08),
            "leaps over an octave": 4 * max(0, g("melodic_leap_gt8ve", 0) - 0.03),
        }
        mu, sd = self.typical
        pen["too predictable"] = 1.2 * max(0, (lp - mu) / sd - 1)
        pen["too erratic"] = 0.8 * max(0, (mu - lp) / sd - 1)
        st = [b.on for b in s.bars]
        bl = [[] for _ in st]
        for n in s.notes:
            bl[bisect.bisect_right(st, n.on) - 1].append(n)
        pen |= {k: 0.35 * v for k, v in oddness(surface(bl), self.norms).items()}
        rh = [n.pitch for n in s.notes if n.hand == 0]
        lh = [n.pitch for n in s.notes if n.hand == 1]
        empty = sum(not any(n.hand == h for n in b) for b in notes for h in (0, 1)) / (2 * len(notes))
        pen["silent hands"] = 1.5 * empty
        if rh and lh:
            pen["hands collide"] = 0.15 * max(0, 8 - (np.mean(rh) - np.mean(lh)))
            pen["register"] = 0.05 * (max(0, max(rh) - 92) + max(0, 28 - min(lh)))
        bonus = 0.0
        fin = chords[-1][-1] if chords[-1] else None
        if fin and cad in ("PAC", "IAC", "HC"):
            last = [n for n in notes[-1] if n.on == fin.on]
            top = max((n.pitch for n in last if n.hand == 0), default=None)
            bass = min((n.pitch for n in last), default=None)
            if bass is not None and bass % 12 == fin.bass:
                bonus += 0.5
            if top is not None and (top % 12 == fin.root if cad == "PAC" else top % 12 in fin.pcs):
                bonus += 0.5
        return bonus - sum(pen.values()), {**{k: round(float(v), 3) for k, v in pen.items() if v > 0.001}, "cadence": bonus, "logprob": round(lp, 3)}

    def close(self, p, tonic, mode):
        """End the movement: everything after the final cadence chord becomes one held tonic."""
        fin = p.chords[-1][-1]
        fin.root, fin.bass, fin.ctype = tonic, tonic, "m" if mode == T.MINOR else "M"
        tops = [n.pitch for b in p.notes[-2:] for n in b if n.hand == 0 and (b is not p.notes[-1] or n.on <= fin.on)]
        keep = [n for n in p.notes[-1] if n.on < fin.on]
        for n in keep:
            n.dur = min(n.dur, fin.on - n.on)
        p.notes[-1] = keep + _closing_chord(tonic, mode, tops[-1] if tops else 72, fin.on, self.bar.length - fin.on)

    def close_dim7(self, p, root):
        """Hold a quiet diminished seventh on `root` (the leading tone of the key that comes next)."""
        fin = p.chords[-1][-1]
        fin.tonic, fin.mode, fin.root, fin.bass, fin.ctype = (root + 1) % 12, T.MINOR, root, root, "o7"
        tops = [n.pitch for b in p.notes[-2:] for n in b if n.hand == 0]
        keep = [n for n in p.notes[-1] if n.on < fin.on]
        for n in keep:
            n.dur = min(n.dur, fin.on - n.on)
        top = min(range(60, 85), key=lambda x: (x % 12 != (root + 9) % 12, abs(x - (tops[-1] if tops else 72))))
        low = min(range(28, 46), key=lambda x: (x % 12 != root, abs(x - 38)))
        L = self.bar.length - fin.on
        p.notes[-1] = keep + [Note(fin.on, L, x, 0) for x in (top, top - 3, top - 6, top - 9)] + [Note(fin.on, L, x, 1) for x in (low, low + 12)]

    # ---- the whole movement, one phrase at a time so it can be paused and resumed
    @staticmethod
    def start(form="sonata", tonic=0, mode=1, meter=None, energy=1.0, name="untitled"):
        build, default_meter, _ = FORMS[form]
        return dict(form=form, tonic=tonic, mode=mode, meter=meter or default_meter, energy=energy, name=name,
                    specs=build(mode, energy), done=[])

    def step(self, state, verbose=False, variant=None):
        """Write the next phrase of the form (restatements come free), then stop.

        With `variant`, write one candidate only (one harmony plan, this composer's drafts), seeded by
        the variant number, so several machines can each offer a version and the best can be kept."""
        num, den = map(int, state["meter"].split("/"))
        self.bar = Bar(0, num * 4 * TPQ // den, num, den)
        specs, done, tonic = state["specs"], state["done"], state["tonic"]
        by = {p.spec.name: p for p in done}
        wrote = False
        while len(done) < len(specs):
            i = len(done)
            sp = specs[i]
            if sp.copy is None and wrote:
                break
            v = 0 if variant is None else variant
            random.seed(f"{self.seed}-{i}-{v}")
            np.random.seed((self.seed * 7919 + i * 131 + v) % 2 ** 32)
            k_tonic = (tonic + sp.key[0]) % 12
            if sp.copy:
                out = transpose_phrase(by[sp.copy], sp.shift, tonic, sp.key[1])
                out.spec = copy.copy(sp)
                out.critic = {"restates": sp.copy}
                out.roman = " | ".join(" ".join(c.name for c in b) for b in out.chords)
            else:
                out = self.write(sp, k_tonic, by, done, specs, tries=1 if variant is not None else None)
                wrote = True
            done.append(out)
            by[sp.name] = out
            if verbose:
                print(f"{sp.name:5s} {T.key_name(k_tonic, sp.key[1]):9s} {sp.bars}b {out.cad:4s} {out.roman}\n      {out.critic}", flush=True)
        return len(done) == len(specs)

    def write(self, sp, k_tonic, by, done, specs, tries=None):
        num, den = self.bar.num, self.bar.den
        to = sp.to or sp.key
        rel_to = ((to[0] - sp.key[0]) % 12, to[1])
        seed = given = None
        if sp.opening:
            src = by[sp.opening]
            keep = 2 if sp.bars >= 4 else 1
            given = copy.deepcopy(src.notes[:keep])
            seed = [c for c in src.plan if c.bar < keep]
        reused = any(x.copy == sp.name or x.opening == sp.name for x in specs)
        ref = None
        if sp.vary:                              # same chords as the theme, recast in this phrase's key and mode
            src = by[sp.vary]
            ref = transpose_phrase(src, (sp.key[0] - src.spec.key[0]) % 12, (k_tonic - sp.key[0]) % 12, sp.key[1])
        best = None
        for _ in range(tries or (1 if self.drafts == 1 else 4 if reused else 3)):   # fresh harmony if the phrase disappoints
            t0 = time.time()
            if ref:
                pl, chords = getattr(ref, "plan", None) or [], copy.deepcopy(ref.chords)
            else:
                pl = self.plan.phrase(sp.key[1], f"{num}/{den}", sp.bars, sp.cad, rel_to, sp.tonic_start,
                                      style=f"beethoven_{self.period}", seed_chords=seed)
                chords = [[] for _ in range(sp.bars)]
                for c in pl:
                    t = (k_tonic + c.key[0]) % 12
                    chords[c.bar].append(Chord(c.pos, t, c.key[1], (t + c.chord[0]) % 12, c.chord[1], (t + c.chord[2]) % 12))
            self.timing["plan"] += time.time() - t0
            dn = self.texture(sp.bars, sp.busy, sp.cad)
            if given:                            # an answering phrase keeps its partner's texture
                dn[:-1] = by[sp.opening].rates[: len(dn) - 1]
            ds = []
            t0 = time.time()
            for _ in range(2 if reused and self.drafts > 1 else 1):
                ds += self.draft(self.context(done, by.get(sp.theme or sp.vary)), chords, dn, sp.cad, given or [])
            t1 = time.time()
            self.timing["draft"] += t1 - t0
            for n, lp in ds:
                sc, why = self.judge(n, chords, sp.cad, lp, k_tonic, sp.key[1])
                if sc > -50 and (best is None or sc > best[0]):
                    best = (sc, why, n, chords, dn, pl)
            self.timing["judge"] += time.time() - t1
            if best and best[0] > 0.6:
                break
        if best is None:
            raise RuntimeError(f"could not write {sp.name}")
        sc, why, n, chords, dn, pl = best
        roman = " | ".join(" ".join(c.name for c in b) for b in chords) if ref else describe(pl)
        out = PhraseOut(sp, chords, n, dn, sp.cad, roman, {"score": round(float(sc), 2), **why} | ({"varies": sp.vary} if ref else {}))
        out.plan = pl
        return out

    def finish(self, state):
        done = state["done"]
        if state.get("attacca") is not None:     # end on a diminished seventh that leads into the next movement
            self.close_dim7(done[-1], state["attacca"])
        else:
            self.close(done[-1], state["tonic"], state["mode"])
        s = to_score(done, self.bar, (state["tonic"], state["mode"]))
        s.name = state["name"]
        return s, done

    def compose(self, form="sonata", tonic=0, mode=1, meter=None, energy=1.0, verbose=True, name="untitled"):
        state = self.start(form, tonic, mode, meter, energy, name)
        while not self.step(state, verbose):
            pass
        return self.finish(state)


# ---------------------------------------------------------------- saving work in progress (the web service is stateless)
def dump_state(state) -> dict:
    ph = []
    for p in state["done"]:
        ph.append(dict(
            name=p.spec.name, cad=p.cad, roman=p.roman, critic=p.critic, rates=[list(r) for r in p.rates],
            chords=[[[c.on, c.tonic, c.mode, c.root, c.ctype, c.bass] for c in b] for b in p.chords],
            notes=[[[n.on, n.dur, n.pitch, n.hand] for n in b] for b in p.notes],
            plan=[[c.bar, c.pos, list(c.key), list(c.chord)] for c in getattr(p, "plan", None) or []]))
    return {k: v for k, v in state.items() if k not in ("specs", "done")} | {"done": ph}


def load_state(d) -> dict:
    specs = FORMS[d["form"]][0](d["mode"], d["energy"])
    by = {sp.name: sp for sp in specs}
    done = []
    for p in d["done"]:
        q = PhraseOut(by[p["name"]], [[Chord(*c) for c in b] for b in p["chords"]], [[Note(*n) for n in b] for b in p["notes"]],
                      [tuple(r) for r in p["rates"]], p["cad"], p["roman"], p["critic"])
        q.plan = [PlanChord(c[0], c[1], tuple(c[2]), tuple(c[3])) for c in p["plan"]]
        done.append(q)
    return {k: v for k, v in d.items() if k != "done"} | {"specs": specs, "done": done}


def release(bars, chords, length, hang=TPQ):
    """Let go of notes when the harmony leaves them behind.

    A note foreign to the next chord may hang over it as a suspension for up to one beat, and
    nothing rings past the end of its phrase.
    """
    ch = [(b * length + c.on, c.pcs) for b, cs in enumerate(chords) for c in cs]
    for b, ns in enumerate(bars):
        for n in ns:
            on = b * length + n.on
            end = min(on + n.dur, len(bars) * length)
            for t, pcs in ch:
                if on < t < end and n.pitch % 12 not in pcs:
                    end = min(end, t + hang)
                    break
            n.dur = max(1, end - on)
    return bars


def _closing_chord(tonic, mode, top, at, length):
    """Full tonic chord: octave in the left hand, triad under the melody's last note in the right."""
    third = 3 if mode == T.MINOR else 4
    top = min(range(60, 85), key=lambda p: (p % 12 != tonic, abs(p - top)))
    low = min(range(28, 46), key=lambda p: (p % 12 != tonic, abs(p - 38)))
    rh = [top, top - 5, top - 12 + third, top - 12]
    return [Note(at, length, p, 0) for p in rh] + [Note(at, length, p, 1) for p in (low, low + 12)]


def to_score(ph: list[PhraseOut], bar: Bar, home) -> Score:
    bars, notes, chords, phrases, t = [], [], [], [], 0
    for p in ph:
        a = t
        end = t
        for b in range(len(p.notes)):
            bars.append(Bar(t, bar.length, bar.num, bar.den))
            for c in p.chords[b]:
                chords.append(Chord(t + c.on, c.tonic, c.mode, c.root, c.ctype, c.bass))
                end = t + c.on
            notes += [Note(t + n.on, n.dur, n.pitch, n.hand) for n in p.notes[b]]
            t += bar.length
        phrases.append(Phrase(a, end, p.cad))
    notes.sort(key=lambda n: (n.on, n.pitch))
    return Score("", "claudewig", home, bars, notes, chords, phrases)
