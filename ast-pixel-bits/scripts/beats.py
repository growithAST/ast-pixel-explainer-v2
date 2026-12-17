#!/usr/bin/env python3
"""Measure the viewer's own song (numpy + ffmpeg, no librosa): BPM, the beat grid, and its loud and quiet parts.
  python3 beats.py SONG.mp3 [--film-beats 64 --j1 16 --j2 48]   -> prints JSON (also SONG.beats.json)

The film is then built at this BPM (never speed the song up or down) and the song's parts are chosen on beats:
  hook  = the loudest stretch,  2D slow part = the quietest stretch after it,  real speed = loud again."""
import argparse, json, subprocess
from pathlib import Path
import numpy as np

SR = 22050; HOP = 256


def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def onset_env(y):
    n = 1024; frames = np.lib.stride_tricks.sliding_window_view(np.pad(y, (n // 2, n // 2)), n)[::HOP]
    S = np.log1p(30 * np.abs(np.fft.rfft(frames * np.hanning(n), axis=1)))
    flux = np.maximum(0, np.diff(S, axis=0)).sum(1); flux = np.concatenate([[0], flux])
    flux -= np.convolve(flux, np.ones(16) / 16, "same"); return np.maximum(flux, 0)


def comb(env, bpm, fps):
    """mean onset strength on the best-placed beat grid of this tempo (and its phase)"""
    p = 60 * fps / bpm; k = np.arange(0, (len(env) - 2) / p - 1)
    ph = np.arange(0, p, 0.5)[:, None]; pos = ph + k[None, :] * p
    i = pos.astype(int); fr = pos - i
    v = (env[i] * (1 - fr) + env[i + 1] * fr).mean(1)
    j = int(np.argmax(v)); return v[j], float(ph[j, 0])


def tempo(env, fps, lo=70, hi=180):
    """comb search over 70-180 BPM, a gentle preference for 90-150, then a fine pass (0.01 BPM)"""
    cands = np.arange(lo, hi, 0.25)
    sc = np.array([comb(env, b, fps)[0] for b in cands]) * np.exp(-0.5 * (np.log2(cands / 120) / 0.9) ** 2)
    b0 = cands[int(np.argmax(sc))]
    fine = np.arange(b0 - 0.4, b0 + 0.4, 0.01)
    fs = [comb(env, b, fps)[0] for b in fine]
    bpm = float(fine[int(np.argmax(fs))])
    if bpm < 90 and comb(env, 2 * bpm, fps)[0] >= 0.55 * max(fs):   # a half-time reading of a fast song: count the real beat
        bpm *= 2
    return bpm


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("song"); ap.add_argument("--film-beats", type=float, default=64)
    ap.add_argument("--j1", type=float, default=16); ap.add_argument("--j2", type=float, default=48)
    a = ap.parse_args()
    y = load(a.song); env = onset_env(y); fps = SR / HOP
    bpm = tempo(env, fps); period = 60 / bpm * fps
    best = comb(env, bpm, fps)[1]
    beats = np.arange(best, len(env) - 1, period) / fps
    B = 60 / bpm
    rms = np.sqrt(np.convolve(y ** 2, np.ones(SR) / SR, "same"))[::SR // 4]          # 4 values a second
    loud = lambda t0, d: rms[int(t0 * 4):int((t0 + d) * 4)].mean() if int((t0 + d) * 4) <= len(rms) else -1
    dur = len(y) / SR; cand = [b for b in beats if b + a.film_beats * B < dur]
    hook = max(cand, key=lambda b: loud(b, a.j1 * B)) if cand else 0.0
    mid = [b for b in beats if b + (a.j2 - a.j1) * B < dur]
    slow = min(mid, key=lambda b: loud(b, (a.j2 - a.j1) * B)) if mid else hook
    far = lambda b, x: abs(b - x) > (a.film_beats - a.j2) * B           # a different part of the song than the hook
    real = max([b for b in beats if b + (a.film_beats - a.j2) * B < dur and far(b, hook)] or [hook], key=lambda b: loud(b, (a.film_beats - a.j2) * B))
    out = dict(song=str(a.song), bpm=round(float(bpm), 2), first_beat=round(float(beats[0]), 3), duration=round(dur, 2),
               song_points=[round(float(hook), 3), round(float(slow), 3), round(float(real), 3)],
               note="song_points = hook (loud), 2D slow part (quiet), real speed (loud), each on a beat")
    Path(a.song).with_suffix(".beats.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out))


if __name__ == "__main__":
    main()
