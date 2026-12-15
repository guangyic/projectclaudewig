"""Draw the opening of the grand sonata as a faint piano roll for the website's masthead."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "output/grand_sonata/sonata.json").read_text())
notes = [n for n in S["movements"][0]["notes"] if n[0] < 42]
lo, hi = min(n[2] for n in notes) - 2, max(n[2] for n in notes) + 2
W, H, T = 1600, 420, 42.0
rows = H / (hi - lo)
out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">']
for on, off, p, v in notes:
    x, w = on / T * W, max(3.0, (off - on) / T * W)
    y = H - (p - lo + 1) * rows
    o = 0.25 + 0.75 * min(1, v / 100)
    out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{rows * .7:.1f}" rx="2" fill="#d8b46a" opacity="{o:.2f}"/>')
out.append("</svg>")
(ROOT / "web/public/hero-roll.svg").write_text("\n".join(out))
print(len(notes), "notes")
