"""Write several versions of each showcase piece, keep the one the critic scores highest, and list
them in output/showcase.json for the website.

  python scripts/audition.py [tries]
"""
import json
import shutil
import subprocess
import sys
import warnings
from pathlib import Path
import numpy as np
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from claudewig import theory as T               # noqa: E402
from claudewig.compose import Composer, movement  # noqa: E402
from claudewig.generate import realise          # noqa: E402
from claudewig.perform import Performer         # noqa: E402

PIECES = [  # period, movement, key, note for the website
    ("early", 1, "G", "An early-period first movement: exposition, development and recapitulation."),
    ("middle", 1, "f", "A middle-period first movement in F minor, the key of the Appassionata."),
    ("late", 2, "E", "A late-period slow movement."),
    ("middle", 3, "Eb", "A middle-period scherzo and trio."),
]

tries = int(sys.argv[1]) if len(sys.argv) > 1 else 3
perf, cand, out = Performer(), ROOT / "runs/cand", ROOT / "output"
out.mkdir(exist_ok=True)
show = []
for period, n, key, note in PIECES:
    mv = movement(period, n)
    tonic, mode = T.parse_note(key)
    title = f"{mv['tempo']} in {T.key_name(tonic, mode)}"
    best = None
    for seed in range(1, tries + 1):
        try:
            _, ph, stem = realise(Composer(seed=seed, period=period), perf, cand, mv["form"], key, seed, mv["bpm"],
                                  mv["energy"], meter=mv["meter"], title=title)
        except RuntimeError as e:
            print("skipped", period, n, seed, e, flush=True)
            continue
        sc = [p.critic["score"] for p in ph if "score" in p.critic]
        total = float(np.mean(sc) + 0.5 * min(sc))          # one bad phrase spoils a piece
        print("==", stem.name, round(total, 2), flush=True)
        if best is None or total > best[0]:
            best = (total, stem)
    if best is None:
        continue
    for f in best[1].parent.glob(best[1].name + ".*"):
        shutil.copy(f, out / f.name)
    wav = out / f"{best[1].name}.wav"
    subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "192000", str(wav), str(wav.with_suffix(".m4a"))], check=True)
    print("KEPT", best[1].name, round(best[0], 2), flush=True)
    show.append(dict(title=f"{period.capitalize()} period · {title}", note=note, file=best[1].name + ".m4a"))
show.append(dict(title="The first full sonata movement · Allegro in C minor",
                 note="The first complete sonata-form movement Claudewig wrote, before the period models.",
                 file="sonata_C_minor_2.m4a"))
(out / "showcase.json").write_text(json.dumps(show, indent=1))
