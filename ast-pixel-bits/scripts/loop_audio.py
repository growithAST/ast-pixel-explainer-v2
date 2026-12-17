#!/usr/bin/env python3
"""Loop mode: add the soundtrack's tail (what plays after DUR) over its head, fading out, so the
end flows straight into the start when the video repeats. Pure numpy + ffmpeg.
  python3 loop_audio.py IN.m4a OUT.m4a DUR [--fade 1.0]"""
import argparse, subprocess, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("dur", type=float); ap.add_argument("--fade", type=float, default=1.0)
a = ap.parse_args(); SR = 48000
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.inp, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
n, f = int(round(a.dur * SR)), int(round(a.fade * SR))
if len(x) < n + f: raise SystemExit(f"need {a.dur + a.fade:.2f} s of audio, got {len(x) / SR:.2f} s (cues.json duration = DUR + tail)")
k = np.linspace(0, np.pi / 2, f)[:, None]
y = x[:n].copy(); y[:f] += x[n:n + f] * np.cos(k)          # the head stays whole (its opening hit); the tail rings out over it
peak = np.abs(y).max(); y *= min(1.0, 0.84 / peak) if peak > 0.84 else 1.0          # keep about -1.5 dBFS
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "256k", a.out],
               input=y.astype(np.float32).tobytes(), check=True)
print(f"loop audio: {a.dur:.3f} s, tail {a.fade:.2f} s folded into the head -> {a.out}")
