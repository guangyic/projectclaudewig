"""Make the browser's piano: 30 sampled notes x 4 velocity layers of the Salamander Grand, as AAC.

Silence trimmed so attacks line up, tails shortened by register and faded. Writes
web/public/piano/*.m4a and web/public/piano/piano.json (layer velocity ranges and tuning).
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
import soundfile as sf
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from claudewig.piano import PC, mapping            # noqa: E402

LAYERS = [3, 7, 11, 15]                            # of 16
src = next((ROOT / "data/piano").rglob("A0v1.wav")).parent
out = ROOT / "web/public/piano"
out.mkdir(parents=True, exist_ok=True)
tops, tune = mapping()
notes = {}
for f in sorted(src.glob("*v1.wav")):
    nm = f.name[:-6]
    if not nm[0] in "ACDF":
        continue
    midi = 12 * (int(nm[-1]) + 1) + PC[nm[:-1]]
    keep = float(np.interp(midi, [21, 60, 84, 108], [9, 7, 4.5, 2.5]))
    for L in LAYERS:
        x, sr = sf.read(src / f"{nm}v{L}.wav", dtype="float32", always_2d=True)
        on = int(np.argmax(np.abs(x).max(1) > 0.02 * np.abs(x).max()))
        x = x[max(0, on - 40): max(0, on - 40) + int(keep * sr)].copy()
        fade = int(0.8 * sr)
        x[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2
        with tempfile.NamedTemporaryFile(suffix=".wav") as t:
            sf.write(t.name, x, sr)
            subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "64000", t.name, str(out / f"{nm.replace('#', 's')}v{L}.m4a")], check=True)
    notes[midi] = nm.replace("#", "s")
lo = [0] + [tops[l - 2] + 1 for l in LAYERS[1:]]   # layer chosen by velocity: each covers up to the next
meta = dict(notes={int(k): v for k, v in sorted(notes.items())}, layers=LAYERS, layer_floor=lo,
            tune={int(k): v for k, v in tune.items()}, credit="Salamander Grand Piano V3, Alexander Holm, CC BY 3.0")
(out / "piano.json").write_text(json.dumps(meta))
print(len(notes), "notes;", sum(p.stat().st_size for p in out.glob("*.m4a")) / 1e6, "MB")
