"""Spectrograms of Ludwig (2017) and Claudewig (2026), both rendered on the same sampled piano -> docs/img/spectrograms.png"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
CLIPS = [("Ludwig, 2017: a three-layer LSTM", ROOT / "output/ludwig2017.wav", 0),
         ("Claudewig, 2026: Sonata in C minor, I. Allegro assai, opening", ROOT / "output/grand_sonata/1_allegro.wav", 0),
         ("Claudewig, 2026: II. Andante con moto, variation 3", ROOT / "output/grand_sonata/2_andante.wav", 254)]
SECS = 30
fig, axes = plt.subplots(len(CLIPS), 1, figsize=(15, 3.4 * len(CLIPS)), sharex=True)
for ax, (title, path, start) in zip(axes, CLIPS):
    info = sf.info(path)
    x, sr = sf.read(path, start=int(start * info.samplerate), frames=int(SECS * info.samplerate), dtype="float32")
    x = x.mean(1) if x.ndim > 1 else x
    n, hop = 8192, 512
    win = np.hanning(n)
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, (0, n)), n)[::hop] * win
    S = np.abs(np.fft.rfft(frames, axis=1)).T
    f = np.fft.rfftfreq(n, 1 / sr)
    keep = (f >= 27.5) & (f <= 4200)
    db = 20 * np.log10(S[keep] + 1e-6)
    db = np.clip(db - db.max(), -80, 0)
    t = np.arange(S.shape[1]) * hop / sr
    ax.pcolormesh(t, f[keep], db, shading="auto", cmap="magma", rasterized=True)
    ax.set_yscale("log")
    ticks = [55, 110, 220, 440, 880, 1760, 3520]
    ax.set_yticks(ticks); ax.set_yticklabels(["A1", "A2", "A3", "A4", "A5", "A6", "A7"])
    ax.set_xlim(0, SECS); ax.set_title(title, loc="left", fontsize=13, weight="bold")
    ax.set_ylabel("pitch")
axes[-1].set_xlabel("seconds")
fig.suptitle("What the two models sound like, as spectrograms (same piano, same 30 seconds of length)", x=0.01, ha="left",
             fontsize=15, weight="bold")
fig.tight_layout()
fig.savefig(ROOT / "docs/img/spectrograms.png", dpi=130, bbox_inches="tight", facecolor="white")
print("ok")
