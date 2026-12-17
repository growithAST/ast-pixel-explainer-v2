#!/usr/bin/env python3
"""ast-pixel-bits mixer (numpy + ffmpeg): turns a cue sheet into the film's soundtrack, -14 LUFS, -1.5 dB peak.
  python3 mix.py cues.json OUT.m4a

cues.json = {"duration": s, "lufs": -14, "music": [...], "sfx": [...]}  (times in seconds)
 music item: src, from, to, src_start (s in the song), fade_in, fade_out, db,
             auto: [[t, {"db": x, "lp": hz, "hp": hz}], ...]  (film time; linear between points),
             tapestop: [t0, t1]  (the music slows to a stop between t0 and t1, like a tape)
 sfx item:   src, at, db, dur, fade_out, align ("start" | "peak": its loudest moment lands on `at`), lead_s,
             duck (dB the music dips under it)
Any file ffmpeg can read works (wav, mp3, m4a)."""
import json, subprocess, sys
from pathlib import Path
import numpy as np

SR = 48000


def load(src):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


def db(x): return 10 ** (x / 20)


def onepole(x, fc, high=False):
    """time-varying one-pole filter, run in 256-sample blocks (cutoff fixed inside a block)"""
    y = np.empty_like(x); s = np.zeros(2)
    for b0 in range(0, len(x), 256):
        blk = x[b0:b0 + 256]; a = np.exp(-2 * np.pi * min(max(fc[b0], 10), SR / 2.2) / SR)
        out = np.empty_like(blk)
        for i in range(len(blk)):
            s = a * s + (1 - a) * blk[i]; out[i] = s
        y[b0:b0 + 256] = out
    return x - y if high else y


def automation(auto, key, t, default):
    pts = [(p[0], p[1][key]) for p in auto if key in p[1]]
    if not pts: return np.full(len(t), default, float)
    xs, ys = zip(*sorted(pts)); return np.interp(t, xs, ys)


def place_music(out, c, cache):
    song = cache.setdefault(c["src"], load(c["src"]))
    f0, f1 = c["from"], c["to"]; n = int((f1 - f0) * SR); i0 = int(f0 * SR)
    t = f0 + np.arange(n) / SR
    pos = (c.get("src_start", 0.0) - f0) + t                       # song time for every output sample
    if c.get("tapestop"):
        a, b = c["tapestop"]; L = b - a
        u = np.clip((t - a) / L, 0, 1)
        pos = np.where(t < a, pos, (c.get("src_start", 0.0) - f0) + a + L * (u - u * u / 2))   # rate 1 -> 0
    idx = np.clip(pos * SR, 0, len(song) - 2); k = idx.astype(int); fr = (idx - k)[:, None]
    seg = song[k] * (1 - fr) + song[k + 1] * fr
    if c.get("tapestop"):
        a, b = c["tapestop"]; seg *= np.clip((b - t) / max(1e-3, b - a) * 3, 0, 1)[:, None] ** 0.5
    auto = c.get("auto", [])
    g = db(automation(auto, "db", t, 0.0) + c.get("db", 0.0))
    if any("lp" in p[1] for p in auto):
        lp = automation(auto, "lp", t, 20000)
        if lp.min() < 18000: seg = onepole(seg, lp)
    if any("hp" in p[1] for p in auto):
        hp = automation(auto, "hp", t, 10)
        if hp.max() > 30: seg = onepole(seg, hp, high=True)
    fi, fo = c.get("fade_in", 0.0), c.get("fade_out", 0.0)
    if fi > 0: g *= np.clip((t - f0) / fi, 0, 1)
    if fo > 0: g *= np.clip((f1 - t) / fo, 0, 1)
    m = min(n, len(out) - i0)
    if m > 0: out[i0:i0 + m] += (seg * g[:, None])[:m]


def place_sfx(out, duckc, c, cache):
    x = cache.setdefault(c["src"], load(c["src"]))
    if c.get("dur"): x = x[:int(c["dur"] * SR)].copy()
    else: x = x.copy()
    fo = c.get("fade_out", 0.0)
    if fo > 0:
        k = int(fo * SR); x[-k:] *= np.linspace(1, 0, min(k, len(x)))[:, None]
    at = c["at"]
    if c.get("align") == "peak":
        pk = int(np.argmax(np.abs(x).sum(1))) / SR
        at -= min(pk, c.get("lead_s", pk))
    i0 = int(round(at * SR))
    if i0 < 0: x = x[-i0:]; i0 = 0
    m = min(len(x), len(out) - i0)
    if m <= 0: return
    out[i0:i0 + m] += x[:m] * db(c.get("db", 0.0))
    if c.get("duck"):
        hold = m + int(0.2 * SR); d = np.full(hold, db(-c["duck"]))
        d[:int(0.01 * SR)] = np.linspace(1, db(-c["duck"]), int(0.01 * SR))
        d[-int(0.2 * SR):] = np.linspace(db(-c["duck"]), 1, int(0.2 * SR))
        e = min(hold, len(duckc) - i0); duckc[i0:i0 + e] = np.minimum(duckc[i0:i0 + e], d[:e])


def main(cues, out):
    C = json.load(open(cues)); base = Path(cues).parent
    fix = lambda p: str(p if Path(p).is_absolute() else (base / p))
    n = int(C["duration"] * SR) + 1
    music, fx, duckc, cache = np.zeros((n, 2)), np.zeros((n, 2)), np.ones(n), {}
    for c in C.get("music", []): place_music(music, dict(c, src=fix(c["src"])), cache)
    for c in C.get("sfx", []): place_sfx(fx, duckc, dict(c, src=fix(c["src"])), cache)
    y = music * duckc[:, None] + fx
    peak = np.abs(y).max(); y *= 0.5 / peak if peak > 0 else 1
    tmp = Path(out).with_suffix(".tmp.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ac", "2", "-ar", str(SR), "-i", "-", str(tmp)], input=y.tobytes(), check=True)
    L = C.get("lufs", -14); P = C.get("peak_db", -1.5)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af", f"loudnorm=I={L}:TP={P}:LRA=11,aresample={SR}",
                    "-c:a", "aac", "-b:a", "256k", str(out)], check=True)
    tmp.unlink()
    print(f"wrote {out}  ({C['duration']:.2f} s, {L} LUFS)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
