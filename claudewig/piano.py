"""Render a performance on a sampled Yamaha C5 (Salamander Grand Piano, CC-BY 3.0, A. Holm).

Beyond playing back samples this models what the mechanism does: dampers that act
continuously with the pedal, undamped top strings, key-release noise, strings ringing in
sympathy while the pedal is down, and a small concert hall.
"""
from __future__ import annotations
from functools import lru_cache
from pathlib import Path
import re
import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt
from .corpus import ROOT

SR = 44100
PC = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


@lru_cache(None)
def library():
    """Index samples as {midi: {layer: path}} plus release noises."""
    notes, rel = {}, {}
    for p in (ROOT / "data/piano").rglob("*.wav"):
        if m := re.fullmatch(r"([A-G]#?)(\d)v(\d+)", p.stem):
            notes.setdefault(12 * (int(m[2]) + 1) + PC[m[1]], {})[int(m[3])] = p
        elif m := re.fullmatch(r"rel(\d+)", p.stem):
            rel[int(m[1]) + 20] = p
    if not notes:
        raise FileNotFoundError("piano samples missing: run scripts/fetch_data.sh")
    return notes, rel


VELTRACK = 0.73                  # the library's own velocity-to-level curve, on top of the layers


@lru_cache(None)
def mapping():
    """Velocity range of each layer and the fine tuning of each sampled note, from the library's SFZ file."""
    tops, tune = {}, {}
    f = next((ROOT / "data/piano").rglob("*Retuned.sfz"))
    for ln in f.read_text(errors="replace").splitlines():
        m = re.search(r"([A-G]#?)(\d)v(\d+)\.wav", ln)
        if not m:
            continue
        op = dict(re.findall(r"(\w+)=(-?\d+)", ln.split(".wav")[1]))
        tops[int(m[3])] = int(op.get("hivel", 127))
        tune[12 * (int(m[2]) + 1) + PC[m[1]]] = int(op.get("tune", 0))
    return [tops[k] for k in sorted(tops)], tune


@lru_cache(360)
def sample(pitch: int, layer: int):
    notes, _ = library()
    src = min(notes, key=lambda k: (abs(k - pitch), k))
    x, sr = sf.read(notes[src][layer], dtype="float32", always_2d=True)
    x = x[: 16 * sr]
    on = np.argmax(np.abs(x).max(1) > 0.02 * np.abs(x).max())     # trim silence so attacks line up
    x = x[max(0, on - 40):]
    ratio = 2 ** ((pitch - src + mapping()[1].get(src, 0) / 100) / 12) * sr / SR
    if abs(ratio - 1) > 1e-6:
        up = 4000
        x = resample_poly(x, up, round(up * ratio), axis=0).astype(np.float32)
    return x


def damp_rate(pitch):
    """Damper strength in nepers per second: bass strings take longer to stop."""
    return np.interp(pitch, [21, 40, 60, 80, 89], [9, 14, 24, 40, 50])


def hall(seconds=2.4, seed=3):
    """Stereo impulse response: early reflections, then a diffuse tail whose treble dies first."""
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = np.zeros((n, 2))
    edges = [90, 250, 700, 2000, 5000, 11000]
    for lo, hi, rt, g in zip(edges, edges[1:], (2.1, 2.0, 1.75, 1.25, 0.7), (0.8, 1, 0.9, 0.6, 0.3)):
        band = sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), rng.standard_normal((n, 2)), axis=0)
        ir += g * band / band.std() * np.exp(-6.91 * t / rt)[:, None]
    ir *= (1 - np.exp(-np.clip(t - 0.022, 0, None) / 0.012))[:, None]
    ir /= np.sqrt((ir ** 2).sum(0))
    for d, g, pan in ((.011, .30, .3), (.017, .26, .75), (.023, .22, .5), (.031, .18, .15), (.041, .14, .85)):
        i = int(d * SR)
        ir[i] += g * np.array([1 - pan, pan]) * 1.4
    return ir


def sympathetic(seconds=3.0, seed=5):
    """Response of the open strings: 88 quiet decaying tones that answer whatever is played."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * SR)) / SR
    ir = np.zeros((len(t), 2))
    for p in range(21, 96):
        f = 440 * 2 ** ((p - 69) / 12)
        for h in (1, 2, 3):
            if f * h < 6000:
                a = 0.8 ** h / (1 + (f * h / 900))
                for ch in (0, 1):
                    ir[:, ch] += a * np.sin(2 * np.pi * f * h * (1 + 2e-4 * h * h) * t + rng.uniform(0, 6.28)) * np.exp(-t * (0.9 + f * h / 900))
    ir *= np.minimum(1, t / 0.02)[:, None]
    return ir / np.sqrt((ir ** 2).sum(0))


def master(x, loud=-17.0, ceiling=0.89, most=6.0):
    """Set the level by the loud passages rather than one peak, then catch stray peaks with a slow limiter."""
    sec = x[: len(x) // SR * SR].reshape(-1, SR, 2)
    rms = 20 * np.log10(np.sqrt((sec ** 2).mean((1, 2))) + 1e-9)
    gain = 10 ** ((loud - np.percentile(rms, 90)) / 20)
    gain = min(gain, ceiling / np.abs(x).max() * 10 ** (most / 20))
    x = x * gain
    hop = SR // 200
    pk = np.abs(x).max(1)
    pk = np.pad(pk, (0, -len(pk) % hop)).reshape(-1, hop).max(1)
    need = np.minimum(1, ceiling / np.maximum(pk, 1e-9))
    wide = np.lib.stride_tricks.sliding_window_view(np.pad(need, 20, constant_values=1), 41).min(1)
    k = np.hanning(43)[1:-1]
    g = np.convolve(np.pad(wide, 20, "edge"), k / k.sum(), "valid")
    x = x * np.interp(np.arange(len(x)) / hop, np.arange(len(g)) + 0.5, g)[:, None]
    return x * min(1, ceiling / np.abs(x).max())


def render(notes, pedal, path: Path, wet=0.17, reson=0.06, tail=3.5):
    """notes: (on, off, pitch, velocity) in seconds; pedal: (time, 0..127) steps. Writes a 16-bit WAV."""
    notes = sorted(notes)
    total = max(o for _, o, _, _ in notes) + tail
    n = int(total * SR) + SR
    CR = 200                                                    # control rate for dampers
    ct = np.arange(int(total * CR) + CR) / CR
    if pedal:
        pt, pv = np.array(sorted(pedal), float).T
        ped = np.where(ct < pt[0], 0, pv[np.clip(np.searchsorted(pt, ct, "right") - 1, 0, None)])
    else:
        ped = np.zeros(len(ct))
    ped = np.convolve(ped, np.ones(9) / 9, "same")              # feet are not switches
    contact = np.clip((78 - ped) / 45, 0, 1) ** 1.5             # 1 = dampers fully on the strings
    dry = np.zeros((n, 2), np.float32)
    _, rel = library()
    tops = mapping()[0]
    next_on = {}
    for i in range(len(notes) - 1, -1, -1):
        on, off, p, v = notes[i]
        stop = next_on.get(p, 1e9)
        next_on[p] = on
        layer = 1 + next(k for k, t in enumerate(tops) if v <= t)
        s = sample(int(p), layer) * (v / 127) ** (2 * VELTRACK)
        a = int(on * SR)
        length = min(len(s), n - a)
        k0 = int(on * CR)
        kk = np.arange(k0, min(len(ct), k0 + length * CR // SR + 2))
        rate = np.where(ct[kk] >= off, contact[kk] * (damp_rate(p) if p < 90 else 0.0), 0.0)
        rate = rate + np.where(ct[kk] >= stop, 60.0, 0.0)        # the hammer re-strikes the same string
        env = np.exp(-np.cumsum(rate) / CR)
        dead = np.argmax(env < 1e-4)
        if dead:
            length = min(length, int((dead + 1) * SR / CR))
        e = np.interp(np.arange(length) / SR * CR, np.arange(len(env)), env).astype(np.float32)
        dry[a:a + length] += s[:length] * e[:, None]
        if p in rel and off + 0.5 < total:
            r, _ = _release(p)
            b = int(off * SR)
            m = min(len(r), n - b)
            dry[b:b + m] += r[:m] * 0.016 * (v / 127) ** 0.8
    up = np.interp(np.arange(n) / SR, ct, 1 - contact).astype(np.float32)
    res = fftconvolve(dry * up[:, None], sympathetic(), axes=0)[:n] * np.sqrt(np.maximum(up, 0.0))[:, None]
    body = dry + reson * res
    out = body + wet * fftconvolve(body, hall(), axes=0)[:n]
    out = 0.86 * out + 0.14 * out[:, ::-1]                      # bring the widely spaced microphones in a little
    out = sosfilt(butter(2, 25, "high", fs=SR, output="sos"), out, axis=0)
    out = out[: int(total * SR)]
    out[-SR:] *= np.linspace(1, 0, SR)[:, None] ** 2
    out = master(out)
    sf.write(path, out + np.random.default_rng(0).triangular(-1, 0, 1, out.shape) / 32768, SR, subtype="PCM_16")
    return total


@lru_cache(100)
def _release(p):
    _, rel = library()
    x, sr = sf.read(rel[p], dtype="float32", always_2d=True)
    return x, sr
