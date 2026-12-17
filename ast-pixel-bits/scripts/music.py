#!/usr/bin/env python3
"""ast-pixel-bits default music, written in code (numpy only): chiptune / synth beds at the film's own BPM.
Our own generator, so the music is free to use and monetize, and no track is ever claimed by Content ID.

  python3 music.py OUT.wav --bpm 120 --mood curious --layout groove:16,calm:32,groove:20,end:4 [--seed 3]
  python3 music.py --list                        (moods and what topics they fit)

Sections: groove (full beat), calm (no kick, soft: for slow-motion parts), build (rising last bars), end (final hit + ring).
Because the music is made at the film's BPM and in the film's own section lengths, nothing has to be re-timed."""
import argparse, json, wave
from pathlib import Path
import numpy as np

SR = 48000
MOODS = {   # root (MIDI), scale, chord roots (scale degrees), feel
    "curious": dict(root=57, scale=[0, 2, 3, 5, 7, 9, 10], prog=[0, 5, 2, 6], arp="up16", lead=0.7, fits="everyday machines, how things work, escalators, locks, clocks"),
    "drive":   dict(root=52, scale=[0, 2, 3, 5, 7, 8, 10], prog=[0, 0, 5, 6], arp="pulse8", lead=0.9, fits="engines, cars, bikes, racing, speed"),
    "uplift":  dict(root=62, scale=[0, 2, 4, 5, 7, 9, 11], prog=[0, 4, 5, 3], arp="updown16", lead=0.8, fits="flight, planes, helicopters, rockets, wonder"),
    "calm":    dict(root=53, scale=[0, 2, 4, 7, 9], prog=[0, 3, 1, 4], arp="sparse8", lead=0.5, fits="nature, water, plants, weather, gentle topics"),
    "tech":    dict(root=48, scale=[0, 2, 3, 5, 7, 8, 11], prog=[0, 6, 5, 4], arp="fast16", lead=0.8, fits="electricity, circuits, computers, phones, AC"),
    "retro":   dict(root=55, scale=[0, 2, 4, 5, 7, 9, 11], prog=[0, 5, 3, 4], arp="up16", lead=1.0, fits="any topic, classic 8-bit arcade feel"),
}
GAIN = dict(kick=0.55, snare=0.32, hat=0.14, bass=0.42, arp=0.17, lead=0.21, pad=0.12)


def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
def pulse(f, n, duty=0.5):
    ph = (np.arange(n) * f / SR) % 1.0; return np.where(ph < duty, 1.0, -1.0)
def tri(f, n):
    ph = (np.arange(n) * f / SR) % 1.0; return 4 * np.abs(ph - 0.5) - 1
def adsr(n, a=0.004, d=0.08, s=0.6, r=0.05):
    t = np.arange(n) / SR; L = n / SR
    e = np.where(t < a, t / a, np.where(t < a + d, 1 - (1 - s) * (t - a) / d, s))
    return e * np.clip((L - t) / r, 0, 1)


class Song:
    def __init__(s, bpm, mood, seed):
        s.bpm, s.m, s.rng = bpm, MOODS[mood], np.random.default_rng(seed)
        s.beat = 60.0 / bpm; s.buf = None

    def note(s, m_or_f, t0, dur, kind, gain, pan=0.0, midi=True):
        n = int(dur * SR); i0 = int(t0 * SR)
        if n <= 0 or i0 >= len(s.buf): return
        f = hz(m_or_f) if midi else m_or_f
        if kind == "bass": x = tri(f, n) * adsr(n, 0.003, 0.1, 0.7, 0.03)
        elif kind == "arp": x = pulse(f, n, 0.25) * adsr(n, 0.002, 0.06, 0.25, 0.02)
        elif kind == "lead": x = pulse(f, n, 0.5) * adsr(n, 0.01, 0.12, 0.55, 0.06) * (1 + 0.004 * np.sin(np.arange(n) / SR * 2 * np.pi * 5.5))
        elif kind == "pad": x = (pulse(f, n, 0.5) * 0.5 + tri(f * 1.005, n)) * adsr(n, 0.25, 0.3, 0.8, 0.4) * 0.6
        n = min(n, len(s.buf) - i0); x = x[:n] * gain
        s.buf[i0:i0 + n, 0] += x * (1 - max(0, pan)); s.buf[i0:i0 + n, 1] += x * (1 + min(0, pan))

    def drum(s, kind, t0, gain=1.0):
        i0 = int(t0 * SR)
        if kind == "kick":
            n = int(0.35 * SR); t = np.arange(n) / SR; f = 45 + 110 * np.exp(-t * 28)
            x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
        elif kind == "snare":
            n = int(0.22 * SR); t = np.arange(n) / SR
            x = s.rng.uniform(-1, 1, n) * np.exp(-t * 22) + 0.4 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30)
        else:
            n = int(0.05 * SR); t = np.arange(n) / SR; w = s.rng.uniform(-1, 1, n); x = (w - np.convolve(w, np.ones(4) / 4, "same")) * np.exp(-t * 90)
        n = min(n, len(s.buf) - i0)
        if n > 0: s.buf[i0:i0 + n] += (x[:n] * GAIN[kind] * gain)[:, None]

    def chord(s, bar):
        m = s.m; deg = m["prog"][bar % len(m["prog"])]; sc = m["scale"]
        return [m["root"] + sc[(deg + k) % len(sc)] + 12 * ((deg + k) // len(sc)) for k in (0, 2, 4)]

    def section(s, kind, t0, beats, energy=1.0):
        B = s.beat; bars = max(1, int(round(beats / 4)))
        motif = s.rng.choice(len(s.m["scale"]), 4)
        for bar in range(bars):
            tb = t0 + bar * 4 * B; ch = s.chord(bar); last = bar == bars - 1
            if kind == "end":
                s.drum("kick", tb); s.drum("snare", tb, 0.8)
                for i, n_ in enumerate(ch): s.note(n_ + 12, tb, 4 * B, "pad", GAIN["pad"] * 1.4, pan=(i - 1) * 0.3)
                s.note(ch[0] - 12, tb, 4 * B, "bass", GAIN["bass"]); continue
            for i, n_ in enumerate(ch): s.note(n_, tb, 4 * B, "pad", GAIN["pad"] * (1.3 if kind == "calm" else 0.8), pan=(i - 1) * 0.4)
            # bass
            step = 2 if kind == "calm" else (0.5 if s.m["arp"] in ("pulse8",) else 1)
            k = 0.0
            while k < 4:
                s.note(ch[0] - 12 + (7 if (kind != "calm" and int(k * 2) % 4 == 3) else 0), tb + k * B, step * B * 0.9, "bass", GAIN["bass"] * (0.7 if kind == "calm" else 1))
                k += step
            # arpeggio
            pat = s.m["arp"]; sub = 4 if "16" in pat else 2
            if kind == "calm": sub = 2
            seq = ch + [ch[0] + 12] if pat != "updown16" else ch + [ch[0] + 12, ch[2], ch[1]]
            for j in range(4 * sub):
                if pat == "sparse8" and j % 3 == 1: continue
                if kind == "calm" and j % 2 == 1: continue
                s.note(seq[j % len(seq)] + 12, tb + j * B / sub, B / sub * 0.8, "arp", GAIN["arp"] * (0.7 if kind == "calm" else energy), pan=-0.35)
            # lead (groove + build only): a 4-note motif on chord tones, changed a little every other bar
            if kind in ("groove", "build") and s.m["lead"] > 0:
                sc = s.m["scale"]
                for j, d in enumerate(motif):
                    if (bar + j) % 5 == 4: continue
                    deg = (s.m["prog"][bar % len(s.m["prog"])] + int(d) + (bar % 2) * (j == 3)) % len(sc)
                    s.note(s.m["root"] + 12 + sc[deg], tb + j * B, B * 0.85, "lead", GAIN["lead"] * s.m["lead"], pan=0.3)
            # drums
            if kind in ("groove", "build"):
                for q in range(4):
                    if s.m["arp"] == "pulse8" or q in (0, 2) or (q == 3 and bar % 2): s.drum("kick", tb + q * B)
                    if q in (1, 3): s.drum("snare", tb + q * B)
                    for h in range(2): s.drum("hat", tb + (q + h / 2) * B, 1.0 if h == 0 else 0.6)
                if kind == "build" and last:
                    for r in range(8): s.drum("snare", tb + 2 * B + r * B / 4, 0.4 + r * 0.08)
            elif kind == "calm" and bar % 2 == 1:
                s.drum("hat", tb + 3.5 * B, 0.5)

    def render(s, layout, tail=1.5):
        total = sum(b for _, b in layout) * s.beat + tail
        s.buf = np.zeros((int(total * SR) + 1, 2)); t = 0.0; marks = []
        for kind, beats in layout:
            marks.append(dict(section=kind, start=round(t, 4), beats=beats))
            s.section(kind, t, beats); t += beats * s.beat
        y = s.buf; y /= max(1e-9, np.abs(y).max()) / 0.85
        return y, marks


def write(path, y):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())


def make(out, bpm, mood, layout, seed=1):
    y, marks = Song(bpm, mood, seed).render(layout)
    write(out, y)
    return dict(file=str(out), bpm=bpm, mood=mood, seed=seed, sections=marks)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?"); ap.add_argument("--bpm", type=float, default=120); ap.add_argument("--mood", default="retro", choices=list(MOODS))
    ap.add_argument("--layout", default="groove:16,calm:32,groove:16,end:4"); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list or not a.out:
        for k, v in MOODS.items(): print(f"{k:8s} {v['fits']}")
    else:
        lay = [(p.split(":")[0], float(p.split(":")[1])) for p in a.layout.split(",")]
        info = make(Path(a.out), a.bpm, a.mood, lay, a.seed)
        Path(a.out).with_suffix(".json").write_text(json.dumps(info, indent=1)); print(json.dumps(info))
