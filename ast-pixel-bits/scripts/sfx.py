#!/usr/bin/env python3
"""ast-pixel-bits sound effects, made in code (numpy only): no files to download, no licence to worry about.
  python3 sfx.py OUT_DIR          -> OUT_DIR/<name>.wav for every name in KIT (48 kHz stereo)
Every sound is our own synthesis, so videos made with it are free to monetize."""
import sys, wave
from pathlib import Path
import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def t_(d): return np.arange(int(d * SR)) / SR
def env(n, a=0.002, r=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))
def noise(d): return rng.uniform(-1, 1, int(d * SR))
def lowpass(x, fc):
    """one-pole low-pass; fc may be an array (a sweep)"""
    fc = np.broadcast_to(np.asarray(fc, float), x.shape)
    a = np.exp(-2 * np.pi * np.clip(fc, 10, SR / 2.2) / SR)
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        s = a[i] * s + (1 - a[i]) * x[i]; y[i] = s
    return y
def highpass(x, fc): return x - lowpass(x, fc)
def sweep_sine(f0, f1, d, curve=1.0):
    t = t_(d); f = f0 + (f1 - f0) * (t / d) ** curve
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def norm(x, peak=0.9): m = np.abs(x).max(); return x * (peak / m) if m > 0 else x


def boom():        # low boom hit
    d = 1.6; t = t_(d); x = sweep_sine(110, 38, d, 0.35) * env(len(t), 0.002, 0.45)
    return norm(x + 0.25 * lowpass(noise(d), 400) * env(len(t), 0.001, 0.05))
def whoosh(d=0.6, f0=300, f1=4000, up=True):
    n = int(d * SR); u = np.linspace(0, 1, n); shape = np.sin(np.pi * u) ** 1.5
    fc = (f0 + (f1 - f0) * u) if up else (f1 + (f0 - f1) * u)
    return norm(highpass(lowpass(noise(d), fc), 120) * shape)
def swirl():       # reverse glass swirl: swells into its end
    d = 1.3; n = int(d * SR); u = np.linspace(0, 1, n)
    x = lowpass(noise(d), 300 + 5000 * u ** 2) * u ** 2.5 + 0.3 * sweep_sine(600, 2400, d, 2) * u ** 3
    return norm(x * np.minimum(1, (1 - u) * 60))
def metal_hit(f=420, d=1.2):
    t = t_(d); parts = [1, 2.76, 5.40, 8.93, 13.34]
    x = sum(np.sin(2 * np.pi * f * p * t + p) * np.exp(-t * (3 + 2.2 * p)) / (1 + 0.6 * i) for i, p in enumerate(parts))
    return norm(x * env(len(t), 0.0005, 2) + 0.4 * highpass(noise(d), 2000) * env(len(t), 0.0005, 0.02))
def slam(f=180):
    d = 0.9; t = t_(d)
    body = sweep_sine(f * 1.6, f * 0.6, d, 0.3) * env(len(t), 0.001, 0.12)
    clank = metal_hit(f * 2.3, d)[: len(t)] * 0.45
    return norm(body + clank + 0.5 * lowpass(noise(d), 2500) * env(len(t), 0.0005, 0.03))
def ramp():        # slow-motion "tape down" swoop
    d = 1.2; t = t_(d); return norm(sweep_sine(900, 70, d, 0.6) * env(len(t), 0.01, 0.6) * 0.7 + 0.3 * whoosh(d, 3000, 200, True)[: len(t)])
def burst():       # breathy fire / air burst
    d = 0.6; n = int(d * SR); return norm(lowpass(noise(d), np.linspace(5000, 600, n)) * env(n, 0.003, 0.15))
def flange():
    d = 0.8; n = int(d * SR); x = whoosh(d, 400, 6000)[:n]; m = 0.004 * (1 + np.sin(np.linspace(0, 6 * np.pi, n)))
    idx = np.clip(np.arange(n) - (m * SR).astype(int), 0, n - 1); return norm(x + x[idx])
def riser():
    d = 2.0; n = int(d * SR); u = np.linspace(0, 1, n)
    x = lowpass(noise(d), 200 + 9000 * u ** 2) * u ** 2 + 0.5 * sweep_sine(120, 1400, d, 2.5) * u ** 2
    return norm(x * np.minimum(1, (1 - u) * 80))
def thunder():
    d = 2.5; n = int(d * SR); x = lowpass(noise(d), 260) * env(n, 0.002, 0.8) + 0.6 * sweep_sine(70, 32, d, 0.4) * env(n, 0.002, 0.6)
    return norm(x)
def bass_hit():
    d = 1.0; t = t_(d); return norm(sweep_sine(90, 42, d, 0.3) * env(len(t), 0.001, 0.35))
def scrape():
    d = 1.0; n = int(d * SR); x = highpass(lowpass(noise(d), 3500), 600) * (0.6 + 0.4 * np.sin(np.linspace(0, 40, n)) ** 2)
    return norm(x * np.sin(np.linspace(0, np.pi, n)) + 0.3 * metal_hit(900, d)[:n])
def impact(): return norm(boom() * 0.8 + np.pad(slam(140), (0, len(boom()) - len(slam(140)))) * 0.7)
def engine_rev():
    d = 2.6; t = t_(d); f = 40 + 75 * (1 - np.exp(-t * 1.6))
    ph = 2 * np.pi * np.cumsum(f) / SR
    saw = sum(np.sin(k * ph) / k for k in range(1, 12))
    return norm(lowpass(saw, 1800) * env(len(t), 0.05, 3) + 0.2 * lowpass(noise(d), 800))
def passby():
    d = 2.4; t = t_(d); u = (t - d / 2) / 0.35; f = 160 * (1 - 0.25 * np.tanh(u))
    ph = 2 * np.pi * np.cumsum(f) / SR; x = sum(np.sin(k * ph) / k for k in range(1, 9))
    return norm(lowpass(x, 2200) / (1 + u ** 2) ** 0.7)
def click():
    d = 0.06; n = int(d * SR); return norm(highpass(noise(d), 1500) * env(n, 0.0002, 0.006) + 0.5 * np.sin(2 * np.pi * 2400 * t_(d)) * env(n, 0.0002, 0.01))
def tick(): return click() * 0.6
def pop():
    d = 0.12; t = t_(d); return norm(sweep_sine(900, 300, d, 0.5) * env(len(t), 0.001, 0.03))
def clunk():
    d = 0.35; t = t_(d); return norm(sweep_sine(260, 110, d, 0.4) * env(len(t), 0.001, 0.05) + 0.4 * metal_hit(700, d)[: len(t)])


KIT = {
    "boom": boom, "whoosh1": lambda: whoosh(0.6), "whoosh2": lambda: whoosh(0.7, 250, 5000), "swirl": swirl,
    "metal_hit": metal_hit, "slam1": lambda: slam(180), "slam2": lambda: slam(150), "slam3": lambda: slam(210),
    "ramp": ramp, "burst": burst, "flange": flange, "riser": riser, "thunder": thunder, "bass_hit": bass_hit,
    "scrape": scrape, "impact": impact, "engine_rev": engine_rev, "passby": passby,
    "click": click, "tick": tick, "pop": pop, "clunk": clunk,
}


def write(path, x):
    x = np.clip(x, -1, 1); st = np.stack([x, x], 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype("<i2").tobytes())


def make(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for name, fn in KIT.items():
        p = out / f"{name}.wav"
        if not p.exists():
            write(p, fn())
    return out


if __name__ == "__main__":
    o = make(sys.argv[1] if len(sys.argv) > 1 else "sfx")
    print(len(KIT), "sounds ->", o)
