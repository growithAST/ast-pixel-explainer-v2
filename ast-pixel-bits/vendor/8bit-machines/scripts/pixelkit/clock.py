"""pixelkit.clock - one clock for picture and sound.

The machine has a real speed (rpm) and the film has a time scale (1 = real speed, 1/24 = slow motion). The clock
integrates both into `rev(t)`: how many revolutions the machine has turned by video time t. Every picture is drawn from
rev(t) and every sound is placed where rev(t) crosses an event angle, so sound and picture cannot drift apart.
Created by TechCM.
"""
import numpy as np


class Clock:
    def __init__(self, dur, hz=1000):
        self.dur = float(dur); self.hz = hz; n = int(self.dur * hz) + 2
        self.t = np.arange(n) / hz; self.scale = np.ones(n); self.rpm = np.full(n, 600.0); self._rev = None

    def _span(self, t0, t1): return max(0, int(t0 * self.hz)), min(len(self.t), int(t1 * self.hz))

    def set_scale(self, t0, t1, value, ramp=0.0):
        """Time scale `value` on [t0, t1). ramp > 0 glides (in log space) from the value just before t0."""
        a, b = self._span(t0, t1)
        if b <= a: return
        self.scale[a:b] = value
        if ramp > 0 and a > 0:
            r = min(b - a, int(ramp * self.hz)); prev = self.scale[a - 1]
            u = np.linspace(0, 1, r, endpoint=False); u = u * u * (3 - 2 * u)
            self.scale[a:a + r] = np.exp(np.log(prev) + (np.log(value) - np.log(prev)) * u)
        self._rev = None

    def set_rpm(self, t0, t1, a_rpm, b_rpm=None, curve=1.0):
        """Machine speed on [t0, t1): constant, or gliding a_rpm -> b_rpm (curve>1 = late surge)."""
        a, b = self._span(t0, t1)
        if b <= a: return
        if b_rpm is None: self.rpm[a:b] = a_rpm
        else:
            u = np.linspace(0, 1, b - a) ** curve
            self.rpm[a:b] = np.exp(np.log(a_rpm) + (np.log(b_rpm) - np.log(a_rpm)) * u)
        self._rev = None

    def build(self):
        rate = np.maximum(self.rpm, 1e-3) / 60.0 * np.maximum(self.scale, 1e-6)     # revolutions per second of video
        self.rate = rate; self._rev = np.concatenate([[0.0], np.cumsum(rate[:-1])]) / self.hz
        return self

    def rev(self, t):
        if self._rev is None: self.build()
        return float(np.interp(t, self.t, self._rev))

    def rev_array(self, times):
        if self._rev is None: self.build()
        return np.interp(times, self.t, self._rev)

    def scale_at(self, t): return float(np.interp(t, self.t, self.scale))
    def rpm_at(self, t): return float(np.interp(t, self.t, self.rpm))

    def rate_at(self, t):
        if self._rev is None: self.build()
        return float(np.interp(t, self.t, self.rate))

    def times(self, every=1.0, offset=0.0, t0=0.0, t1=None):
        """Video times at which the machine passes `offset + k*every` revolutions (k = 0, 1, 2 ...)."""
        if self._rev is None: self.build()
        t1 = self.dur if t1 is None else t1; r0, r1 = self.rev(t0), self.rev(t1)
        k0 = int(np.ceil((r0 - offset) / every - 1e-9)); k1 = int(np.floor((r1 - offset) / every))
        if k1 < k0: return np.zeros(0)
        target = offset + np.arange(k0, k1 + 1) * every
        return np.interp(target, self._rev, self.t)


class Track:
    """A named stream of events (a firing cylinder, a commutator switch, a gear tooth, a pump stroke)."""
    def __init__(self, name, times, sound=None, gain=1.0, pan=0.0, pop=None, at=None, shake=1.0, glow=None):
        self.name = name; self.times = np.asarray(times, dtype=np.float64); self.sound = sound; self.gain = gain
        self.pan = pan; self.pop = pop; self.at = at; self.shake = shake; self.glow = glow

    def since(self, t):
        """Seconds since the most recent event (a large number if none yet)."""
        i = int(np.searchsorted(self.times, t, side="right")) - 1
        return float(t - self.times[i]) if i >= 0 else 1e9

    def index(self, t):
        return int(np.searchsorted(self.times, t, side="right")) - 1

    def recent(self, t, window):
        i1 = int(np.searchsorted(self.times, t, side="right")); i0 = int(np.searchsorted(self.times, t - window, side="left"))
        return [(i, float(t - self.times[i])) for i in range(i0, i1)]

    def rate(self, t):
        """Events per second around time t."""
        i = self.index(t)
        if i < 0 or len(self.times) < 2: return 0.0
        j = min(max(i, 0), len(self.times) - 2); gap = self.times[j + 1] - self.times[j]
        return float(1.0 / gap) if gap > 0 else 0.0
