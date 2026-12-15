"""Claudewig composing service (Vercel Python function).

Stateless and incremental. The browser starts a movement, then asks for each phrase several times
at once with different `variant` numbers; every request plans its own harmony and writes a few
drafts, and the browser keeps the candidate with the best critic score and sends that work in
progress back for the next phrase. When nothing is left to write, the request performs the piece and
returns timed notes, pedalling, a piano-roll description and a MIDI file.

POST {period: early|middle|late, movement: 1|2|3, key: "c" | "Eb" ...}                -> plan + state
POST {period, movement, state, variant: 0..7}                                         -> candidate state, score
"""
from __future__ import annotations
import os
for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, os.environ.get("CLAUDEWIG_THREADS", "1"))
import base64
import json
import random
import sys
import tempfile
import time
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from claudewig import theory as T                                   # noqa: E402
from claudewig.compose import MAX_SECONDS, Composer, dump_state, load_state, movement, seconds  # noqa: E402
from claudewig.export import write_midi                              # noqa: E402
from claudewig.perform import Performer                              # noqa: E402
from claudewig.planner import Planner                                # noqa: E402

DRAFTS = int(os.environ.get("CLAUDEWIG_DRAFTS", "3"))
PLAN_BATCH = int(os.environ.get("CLAUDEWIG_PLAN_BATCH", "24"))      # each request needs one good plan, not twelve
PLAN_WANT = int(os.environ.get("CLAUDEWIG_PLAN_WANT", "3"))
_cache: dict = {}


def composer(period, seed):
    c = _cache.get(period)
    if c is None:
        if "planner" not in _cache:
            _cache["planner"] = Planner(batch=PLAN_BATCH, want=PLAN_WANT)
        c = _cache[period] = Composer(seed=seed, drafts=DRAFTS, period=period, planner=_cache["planner"])
    c.seed = seed
    return c


def performer():
    if "perf" not in _cache:
        _cache["perf"] = Performer()
    return _cache["perf"]


def result(comp, state, mv):
    s, ph = comp.finish(state)
    secs, spans = [], []
    for p, q in zip(s.phrases, ph):
        n = len(q.notes) * s.bars[0].length
        spans.append((p.start, p.start + n, *q.spec.dyn))
        if q.spec.section:
            secs.append([p.start, q.spec.section])
    notes, pedal, beats, style = performer().play(s, mv["bpm"], None, spans, state["seed"])
    with tempfile.NamedTemporaryFile(suffix=".mid") as f:
        write_midi(notes, pedal, f.name)
        midi = base64.b64encode(open(f.name, "rb").read()).decode()
    bar = s.bars[0]
    return dict(
        title=state["name"], seconds=round(notes[-1][1], 1),
        notes=[[round(a, 4), round(b, 4), p, v] for a, b, p, v in notes],
        pedal=[[round(t, 4), v] for t, v in pedal],
        score=dict(tpq=24, bar=bar.length, meter=f"{bar.num}/{bar.den}", bars=len(s.bars), sections=secs,
                   notes=[[n.on, n.dur, n.pitch, n.hand] for n in s.notes],
                   chords=[[c.on, c.name] for c in s.chords],
                   beat_times=[round(float(t), 4) for t in beats]),
        phrases=[dict(name=q.spec.name, section=q.spec.section, bars=len(q.notes), cadence=q.cad, harmony=q.roman,
                      critic=q.critic) for q in ph],
        interpretation=int(style), midi=midi)


def handle(req: dict) -> dict:
    t0 = time.time()
    period = req.get("period", "middle")
    number = int(req.get("movement", 1))
    if period not in ("early", "middle", "late") or number not in (1, 2, 3):
        raise ValueError("period must be early, middle or late; movement 1, 2 or 3")
    mv = movement(period, number)
    if seconds(mv["form"], mv["meter"], mv["bpm"], mv["energy"]) > MAX_SECONDS:
        raise ValueError("over the five-minute limit")
    if req.get("state"):
        state = load_state(req["state"])
        seed = state["seed"]
    else:
        tonic, mode = T.parse_note(str(req.get("key", "c")))
        seed = int(req.get("seed") or random.randrange(1, 10 ** 6))
        name = f"{mv['tempo']} in {T.key_name(tonic, mode)}"
        state = Composer.start(mv["form"], tonic, mode, mv["meter"], mv["energy"], name)
        state |= dict(seed=seed, period=period, movement=number)
        return dict(state=dump_state(state), total=len(state["specs"]), done=0, finished=False,
                    title=name, plan=[dict(name=s.name, section=s.section, bars=s.bars, copy=s.copy) for s in state["specs"]])
    comp = composer(period, seed)
    comp.timing = {k: 0.0 for k in comp.timing}
    variant = int(req.get("variant", 0)) % 8
    finished = comp.step(state, variant=variant)
    new = state["done"][len(req["state"]["done"]):]
    scores = [p.critic["score"] for p in new if "score" in p.critic]
    out = dict(total=len(state["specs"]), done=len(state["done"]), finished=finished, variant=variant,
               score=min(scores) if scores else None,
               written=[dict(name=p.spec.name, section=p.spec.section, harmony=p.roman, critic=p.critic) for p in new])
    if finished:
        out["result"] = result(comp, state, mv)
    else:
        out["state"] = dump_state(state)
    out["ms"] = round((time.time() - t0) * 1000)
    out["timing_ms"] = {k: round(v * 1000) for k, v in comp.timing.items()}
    return out


class handler(BaseHTTPRequestHandler):
    def _send(self, code, body):
        data = json.dumps(body, separators=(",", ":")).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 2_000_000:
                return self._send(413, {"error": "request too large"})
            self._send(200, handle(json.loads(self.rfile.read(n) or b"{}")))
        except ValueError as e:
            self._send(400, {"error": str(e)})
        except Exception as e:                                # keep internals out of the response
            print("compose failed:", repr(e), file=sys.stderr)
            self._send(500, {"error": "composition failed, please try again"})

    def do_GET(self):
        self._send(200, {"ok": True, "service": "claudewig", "drafts": DRAFTS})
