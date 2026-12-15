"""Write several versions of each showcase piece and keep the one the critic scores highest."""
import json
import shutil
import sys
import warnings
from pathlib import Path
import numpy as np
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from claudewig.compose import Composer          # noqa: E402
from claudewig.generate import realise          # noqa: E402
from claudewig.perform import Performer         # noqa: E402

tries = int(sys.argv[1]) if len(sys.argv) > 1 else 4
perf, cand, out = Performer(), ROOT / "runs/cand", ROOT / "output"
out.mkdir(exist_ok=True)
for form, key in (("sonata", "c"), ("adagio", "Ab"), ("minuet", "D")):
    best = None
    for seed in range(1, tries + 1):
        try:
            _, ph, stem = realise(Composer(ROOT / "runs/notes.pt", seed), perf, cand, form, key, seed)
        except RuntimeError as e:
            print("skipped", form, seed, e)
            continue
        sc = [p.critic["score"] for p in ph if "score" in p.critic]
        total = float(np.mean(sc) + 0.5 * min(sc))          # one bad phrase spoils a piece
        print("==", stem.name, round(total, 2), sc, flush=True)
        if best is None or total > best[0]:
            best = (total, stem)
    for f in out.glob(f"{form}_*"):
        f.unlink()
    for f in best[1].parent.glob(best[1].name + ".*"):
        shutil.copy(f, out / f.name)
    print("KEPT", best[1].name, round(best[0], 2), flush=True)
