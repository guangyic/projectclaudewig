"""Pick the website's showcase from the pre-composed library: for each slot, the movement the critic liked best
(mean phrase score plus half the worst, since one bad phrase spoils a piece), recorded on the sampled piano.

  python scripts/showcase.py
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from claudewig.piano import render              # noqa: E402

LIB, OUT = ROOT / "web/public/library", ROOT / "output"
SLOTS = [  # period, movement, note
    ("early", 1, "An early-period first movement: exposition, development and recapitulation."),
    ("middle", 1, "A middle-period first movement, Allegro con brio."),
    ("late", 2, "A late-period slow movement, Adagio ma non troppo."),
    ("middle", 3, "A middle-period scherzo and trio."),
]


def quality(r):
    sc = [p["critic"]["score"] for p in r["phrases"] if "score" in p["critic"]]
    return float(np.mean(sc) + 0.5 * min(sc))


show = []
for period, n, note in SLOTS:
    found = [(quality(json.loads(f.read_text())), f) for f in LIB.glob(f"{period}-{n}-*.json")]
    if not found:
        print("nothing yet for", period, n)
        continue
    q, f = max(found)
    r = json.loads(f.read_text())
    stem = f"{period}_{n}_{r['key']}".replace("#", "sharp")
    render([tuple(x) for x in r["notes"]], [tuple(x) for x in r["pedal"]], OUT / f"{stem}.wav")
    subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "192000", str(OUT / f"{stem}.wav"), str(OUT / f"{stem}.m4a")], check=True)
    shutil.copy(f, OUT / f"{stem}.json")
    (OUT / f"{stem}.mid").write_bytes(__import__("base64").b64decode(r["midi"]))
    print(stem, round(q, 2), "of", len(found), flush=True)
    show.append(dict(title=f"{period.capitalize()} period · {r['title']}", note=note, file=f"{stem}.m4a"))
show.append(dict(title="The first full sonata movement · Allegro in C minor",
                 note="The first complete sonata-form movement Claudewig wrote, before the period models.",
                 file="sonata_C_minor_2.m4a"))
(OUT / "showcase.json").write_text(json.dumps(show, indent=1))
