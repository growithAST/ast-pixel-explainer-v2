"""pixelkit.synth - every sound is synthesized: one voice per physical event, plus chip-style interface blips.

The reference format has no music and no voice: the machine itself is the soundtrack. Each event (a combustion, a
switch, a tooth, a stroke) plays one short voice at the exact sample where it happens. In slow motion you hear single
thumps on a beat; at real speed the same thumps run together into a tone whose pitch is the event rate.
Mix: bass-heavy (most energy under 200 Hz), near-mono, loudness-normalized to -14 LUFS, true peak under -1 dB.
Created by TechCM.
"""
import json, re, subprocess, wave
import numpy as np

SR = 44100
TAU = 2 * np.pi


def _t(n): return np.arange(n) / SR


def band(x, lo=0.0, hi=SR / 2, soft=0.3):
    """FFT band-pass with soft edges (numpy only)."""
    n = len(x)
    if n < 8: return x
    X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR); g = np.ones_like(f)
    if lo > 0: g *= np.clip((f - lo * (1 - soft)) / (lo * soft + 1e-9), 0, 1)
    if hi < SR / 2: g *= np.clip((hi * (1 + soft) - f) / (hi * soft + 1e-9), 0, 1)
    return np.fft.irfft(X * g, n)


def noise(n, lo, hi, seed=0):
    return band(np.random.default_rng(seed).standard_normal(n), lo, hi)


def fade(x, a=0.002, r=0.006):
    n = len(x); na, nr = min(n // 2, int(a * SR)), min(n // 2, int(r * SR))
    if na: x[:na] *= np.linspace(0, 1, na)
    if nr: x[-nr:] *= np.linspace(1, 0, nr)
    return x


def sweep(f0, f1, n, curve=0.25):
    """Phase of a tone gliding f0 -> f1 (fast at first when curve < 1)."""
    u = (np.arange(n) / max(1, n)) ** curve
    return np.cumsum(f0 + (f1 - f0) * u) / SR * TAU


def square(ph, duty=0.5): return np.where((ph / TAU) % 1.0 < duty, 1.0, -1.0)


# ------------------------------------------------------------------ event voices: voice(gap_seconds, variant) -> mono
def v_bang(gap, var=0):
    """Combustion / explosion / hammer blow: a pitched sub thump + a burst of exhaust noise + a click."""
    d = float(np.clip(gap * 1.5, 0.035, 1.3)); n = int(d * SR); t = _t(n)              # slow motion = long boomy tails, like stretched sound
    f0, f1 = 108 + 14 * var, 43 + 4 * var; tb = min(d * 0.30, 0.16 + d * 0.12)
    ph = np.cumsum(f1 + (f0 - f1) * np.exp(-t / min(d * 0.16, 0.07))) / SR * TAU
    body = np.tanh(np.sin(ph) * np.exp(-t / tb) * 2.4) / np.tanh(2.4)                  # saturation: audible on phone speakers
    nz = noise(n, 90, 1500, 11 + var) * np.exp(-t / min(d * 0.11, 0.09)) * 0.5
    rumble = noise(n, 28, 110, 21 + var) * np.exp(-t / (d * 0.35)) * (0.5 if d > 0.3 else 0.0)   # the tail that fills the gap between slow bangs
    click = noise(n, 1500, 6000, 31 + var) * np.exp(-t / 0.004) * 0.22
    return fade(body + nz + rumble + click, 0.002, min(0.05, d * 0.2))


def v_thud(gap, var=0):
    """Softer low hit: a valve seating, a piston reversing, a heavy part landing."""
    d = float(np.clip(gap * 1.2, 0.03, 0.3)); n = int(d * SR); t = _t(n)
    body = np.sin(sweep(150 + 10 * var, 62, n)) * np.exp(-t / (d * 0.28))
    return fade(body + noise(n, 150, 900, 41 + var) * np.exp(-t / (d * 0.08)) * 0.3) * 0.8


def v_tick(gap, var=0):
    """Small metallic click: a valve, a gear tooth, a ratchet, a relay, a commutator segment."""
    d = float(np.clip(gap * 0.8, 0.008, 0.05)); n = int(d * SR); t = _t(n)
    x = np.sin(TAU * (2300 + 260 * var) * t) * np.exp(-t / 0.006) + 0.6 * np.sin(TAU * (3900 + 300 * var) * t) * np.exp(-t / 0.004)
    return fade(x + noise(n, 2500, 9000, 51 + var) * np.exp(-t / 0.003) * 0.5, 0.0005) * 0.5


def v_clunk(gap, var=0):
    """Mid-weight mechanical knock: a lever, a clutch plate, a latch, a solenoid."""
    d = float(np.clip(gap, 0.03, 0.16)); n = int(d * SR); t = _t(n)
    x = np.sin(sweep(260 + 20 * var, 120, n)) * np.exp(-t / (d * 0.25)) + noise(n, 300, 2600, 61 + var) * np.exp(-t / (d * 0.12)) * 0.5
    return fade(x) * 0.8


def v_puff(gap, var=0):
    """A breath of gas: intake gulp, exhaust puff, air through a valve, a steam release."""
    d = float(np.clip(gap * 0.9, 0.05, 0.5)); n = int(d * SR); t = _t(n)
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5
    return fade(noise(n, 280 + 60 * var, 2600, 71 + var) * env) * 0.6


def v_hiss(gap, var=0):
    """High, airy: steam, a turbo spooling past, compressed air, a spray."""
    d = float(np.clip(gap * 0.9, 0.05, 0.6)); n = int(d * SR); t = _t(n)
    return fade(noise(n, 3000, 10000, 81 + var) * np.sin(np.pi * np.clip(t / d, 0, 1))) * 0.4


def v_zap(gap, var=0):
    """Electric: a spark jumping, a contact arcing, a coil switching."""
    d = float(np.clip(gap, 0.02, 0.09)); n = int(d * SR); t = _t(n)
    x = square(sweep(2600 - 200 * var, 320, n, 0.5)) * np.exp(-t / (d * 0.35)) * 0.5 + noise(n, 2000, 9000, 91 + var) * np.exp(-t / (d * 0.2)) * 0.5
    return fade(band(x, 200, 9000)) * 0.5


def v_glug(gap, var=0):
    """Liquid: a pump stroke, a bubble, a valve passing fluid."""
    d = float(np.clip(gap * 0.7, 0.04, 0.14)); n = int(d * SR); t = _t(n)
    return fade(np.sin(sweep(210 + 30 * var, 560 + 40 * var, n, 1.0)) * np.sin(np.pi * np.clip(t / d, 0, 1))) * 0.7


def v_ping(gap, var=0):
    """A clear ring: a struck part, a bearing ball, a magnet snapping over, a sensor trigger."""
    d = float(np.clip(gap, 0.05, 0.35)); n = int(d * SR); t = _t(n); f = 1175 * (1 + 0.12 * var)
    return fade((np.sin(TAU * f * t) + 0.4 * np.sin(TAU * f * 2.76 * t)) * np.exp(-t / (d * 0.3))) * 0.4


def v_whoosh(gap, var=0):
    """Something sweeping past: a blade, a rotor tip, a belt lap."""
    d = float(np.clip(gap * 0.9, 0.05, 0.4)); n = int(d * SR); t = _t(n)
    return fade(noise(n, 400, 4000 + 600 * var, 101 + var) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2) * 0.55


VOICES = dict(bang=v_bang, thud=v_thud, tick=v_tick, clunk=v_clunk, puff=v_puff, hiss=v_hiss, zap=v_zap, glug=v_glug, ping=v_ping, whoosh=v_whoosh)


# ------------------------------------------------------------------ interface sounds (chip-style, kept quiet)
def _sq(f, d, duty=0.5):
    n = int(d * SR); return fade(band(square(TAU * f * _t(n), duty), 100, 7000) * np.exp(-_t(n) / (d * 0.6)), 0.001, 0.004)


def ui_title(): return np.concatenate([_sq(196, .07), _sq(262, .07), _sq(392, .14)]) * 0.5
def ui_chapter(): return np.concatenate([_sq(988, .05), _sq(1319, .05), _sq(1976, .09)]) * 0.4
def ui_caption(): return _sq(1319, .045) * 0.3
def ui_label(): return _sq(1760, .025, .25) * 0.25
def ui_x2(): n = int(.16 * SR); return np.concatenate([fade(band(square(sweep(500, 2000, n, 1.0)), 100, 7000)) * 0.35, _sq(2093, .08) * 0.4])


def ui_slow(d=0.9):
    """The power-down as real speed drops into slow motion."""
    n = int(d * SR); return fade(band(square(sweep(820, 70, n, 0.6)), 60, 3000) * np.linspace(1, 0.5, n), 0.01, 0.05) * 0.3


def ui_real(d=0.4):
    n = int(d * SR); return fade(band(square(sweep(140, 1300, n, 1.6)), 80, 6000) * np.linspace(0.3, 1, n), 0.01, 0.02) * 0.3


UI = dict(title=ui_title, chapter=ui_chapter, caption=ui_caption, label=ui_label, x2=ui_x2, slow=ui_slow, real=ui_real)


# ------------------------------------------------------------------ mixing
class Mix:
    def __init__(self, dur):
        self.n = int(dur * SR) + SR // 2; self.L = np.zeros(self.n); self.R = np.zeros(self.n); self.dur = dur

    def add(self, x, t, gain=1.0, pan=0.0):
        i = int(round(t * SR))
        if i >= self.n or i < 0: return
        x = x[:self.n - i]; a = (pan + 1) * np.pi / 4
        self.L[i:i + len(x)] += x * gain * np.cos(a) * 1.414; self.R[i:i + len(x)] += x * gain * np.sin(a) * 1.414

    def track(self, times, voice="bang", gain=1.0, pan=0.0):
        """Place one voice per event. Voices shorten and quieten as events crowd together, so real speed becomes a tone."""
        times = np.asarray(times, dtype=np.float64)
        if len(times) == 0: return
        fn = VOICES[voice] if isinstance(voice, str) else voice
        gaps = np.diff(times); gl = np.concatenate([[gaps[0] if len(gaps) else 1.0], gaps]); gr = np.concatenate([gaps, [gaps[-1] if len(gaps) else 1.0]])
        gap = np.clip(np.minimum(gl, gr), 0.003, 1.5); bins = np.round(np.log2(gap) * 3).astype(int); cache = {}
        pans = pan if hasattr(pan, "__len__") else None
        for i, (te, b, g) in enumerate(zip(times, bins, gap)):
            key = (int(b), i % 3)
            if key not in cache: cache[key] = fn(2.0 ** (b / 3.0), i % 3)
            r = 1.0 / g; amp = gain * (0.55 + 0.45 * min(1.0, r / 25.0)) / (1.0 + r / 10.0) ** 0.22   # single slow hits sit ~5 dB under the real-speed roar
            self.add(cache[key], te, amp, pans[i % len(pans)] if pans is not None else pan)

    def drone(self, clock, mult=1.0, gain=0.25, wave="saw", lo=18.0, hi=50.0, pan=0.0):
        """A continuous tone at mult x the machine's turning rate (motor whine, turbine, hum). Silent below ~18 Hz,
        so it disappears in slow motion and returns at real speed."""
        tt = np.arange(self.n) / SR; rev = clock.rev_array(np.minimum(tt, clock.dur)); ph = rev * mult * TAU
        f = np.gradient(rev) * SR * mult; amp = np.clip((f - lo) / (hi - lo), 0, 1); amp = amp * amp * (3 - 2 * amp)
        if not amp.any(): return
        if wave == "sine": x = np.sin(ph)
        elif wave == "square": x = sum(np.sin(ph * k) / k for k in (1, 3, 5, 7))
        else: x = sum(np.sin(ph * k) / k for k in range(1, 7))
        x = x * amp * gain * np.clip(1 - (tt - clock.dur + 0.05) / 0.05, 0, 1)
        a = (pan + 1) * np.pi / 4; self.L += x * np.cos(a) * 1.414; self.R += x * np.sin(a) * 1.414

    def stereo(self):
        return np.stack([self.L, self.R], 1)[:int(self.dur * SR)]


def master(st, ceiling_db=-1.0):
    """High-pass 22 Hz, glue with a soft clip, set the peak. Loudness is finished by ffmpeg (see loudnorm)."""
    out = np.zeros_like(st)
    for c in range(2): out[:, c] = band(st[:, c], 22, 16000, 0.4)
    pk = np.abs(out).max() or 1.0; out = np.tanh(out / pk * 1.6) / np.tanh(1.6)
    return out * 10 ** (ceiling_db / 20)


def write_wav(path, st):
    a = (np.clip(st, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(a.shape[1] if a.ndim > 1 else 1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(a.tobytes())


def read_audio(ffmpeg, path):
    """Any audio file -> mono float array at 44.1 kHz (decoded by ffmpeg)."""
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0


def envelope(x, win=0.05):
    n = int(win * SR); k = np.ones(n) / n
    return np.sqrt(np.convolve(x * x, k, mode="same"))


def loudnorm_args(ffmpeg, wav, lufs=-14.0, tp=-1.0):
    """Two-pass EBU R128: measure, then return the filter string for a linear (non-pumping) correction."""
    e = subprocess.run([ffmpeg, "-hide_banner", "-i", str(wav), "-af", f"loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", e, re.S)
    if not m: return f"loudnorm=I={lufs}:TP={tp}:LRA=11", None
    j = json.loads(m.group(0))
    f = (f"loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
         f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    return f, j
