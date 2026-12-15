"""Pre-compose a library for the website: every period, movement and key, written by the same code as the
live service but at full quality (8 drafts a phrase, the full harmony planner). Pieces open instantly.

  python scripts/library.py [workers]
Writes web/public/library/{period}-{movement}-{tonic 0-11}-{major|minor}.json (the live service's result).
"""
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[v] = "1"
os.environ.update(CLAUDEWIG_DRAFTS="8", CLAUDEWIG_PLAN_BATCH="96", CLAUDEWIG_PLAN_WANT="12")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web/public/library"
NAMES = ["C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


def job(args):
    import importlib.util
    import warnings
    warnings.filterwarnings("ignore")
    sys.path.insert(0, str(ROOT / "web"))
    spec = importlib.util.spec_from_file_location("api", ROOT / "web/api/compose.py")
    api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)
    period, n, tonic, mode, seed = args
    path = OUT / f"{period}-{n}-{tonic}-{'major' if mode else 'minor'}.json"
    if path.exists():
        return path.name, 0, "kept"
    key = NAMES[tonic] if mode else NAMES[tonic].lower()
    t = time.time()
    for attempt in range(4):
        try:
            r = api.handle(dict(period=period, movement=n, key=key, seed=seed + 7919 * attempt))
            st = api.load_state(r["state"])
            comp = api.composer(period, st["seed"])
            while not comp.step(st):
                pass
            res = api.result(comp, st, api.movement(period, n))
            res |= dict(period=period, movement=n, key=key, seed=st["seed"])
            path.write_text(json.dumps(res, separators=(",", ":")))
            return path.name, round(time.time() - t), min(p["critic"].get("score", 9) for p in res["phrases"])
        except RuntimeError as e:
            err = str(e)
    return path.name, round(time.time() - t), "FAILED " + err


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(p, n, t, m, 1000 + i) for i, (p, n, t, m) in enumerate(
        (p, n, t, m) for n in (3, 2, 1) for p in ("early", "middle", "late") for m in (1, 0) for t in range(12))]
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 8) as pool:
        for k, r in enumerate(pool.imap_unordered(job, jobs), 1):
            print(k, "/", len(jobs), *r, flush=True)
