"""Assemble web/ for Vercel: the composing package (numpy only), model weights, presets and audio."""
import json
import shutil
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from claudewig.compose import MAX_SECONDS, MOVEMENTS, movement, seconds   # noqa: E402

web = ROOT / "web"
pkg = web / "claudewig"
shutil.rmtree(pkg, ignore_errors=True)
pkg.mkdir()
RUNTIME = ["__init__", "theory", "corpus", "tokens", "analysis", "norms", "npmodel", "planner", "compose",
           "perform_data", "perform", "export"]
for m in RUNTIME:
    shutil.copy(ROOT / f"claudewig/{m}.py", pkg / f"{m}.py")
assets = web / "assets"
shutil.rmtree(assets, ignore_errors=True)
assets.mkdir()
for f in ("notes.npz", "planner.npz", "perform.npz", "style.json", "pianists.json"):
    shutil.copy(ROOT / "assets" / f, assets / f)
pre = {p: {m: movement(p, m) | {"seconds": round(seconds(*[movement(p, m)[k] for k in ("form", "meter", "bpm", "energy")]))}
           for m in (1, 2, 3)} for p in MOVEMENTS}
assert all(v["seconds"] <= MAX_SECONDS for p in pre.values() for v in p.values())
(web / "public/presets.json").write_text(json.dumps(pre))
aud = web / "public/audio"
aud.mkdir(exist_ok=True)
show = json.loads((ROOT / "output/showcase.json").read_text()) if (ROOT / "output/showcase.json").exists() else []
for p in show:
    shutil.copy(ROOT / "output" / p["file"], aud / p["file"])
    p["audio"] = f"audio/{p['file']}"
shutil.copy(ROOT / "output/ludwig2017.m4a", aud / "ludwig2017.m4a")
(web / "public/showcase.json").write_text(json.dumps(show))
print("web/ ready:", sum(f.stat().st_size for f in web.rglob("*") if f.is_file()) / 1e6, "MB")
