"""pixelkit.core - the low-resolution world canvas: camera, pixel primitives, halftone light, glow, particles.

The world is drawn at 180x320 with no anti-aliasing (one world pixel = 6 px of the 1080x1920 video), the HUD at 270x480
(one HUD pixel = 4 px). Everything is a pure function of time, so any frame can be drawn on its own.
Created by TechCM.
"""
import math
import numpy as np
from PIL import Image, ImageDraw

W, H = 180, 320            # world canvas
HW, HH = 270, 480          # HUD canvas
CW, CH = 540, 960          # composite buffer (world x3, HUD x2); ffmpeg doubles it to 1080x1920
OW, OH = 1080, 1920
FPS = 30
TAU = math.tau

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32) / 16.0
_BAY = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]


# ---------------------------------------------------------------- colour
def rgb(c):
    """'#rrggbb' or (r,g,b) -> (r,g,b) ints."""
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in c[:3])


def mix(a, b, u):
    a, b = rgb(a), rgb(b); u = max(0.0, min(1.0, u))
    return tuple(int(round(a[i] + (b[i] - a[i]) * u)) for i in range(3))


def shade(c, k):
    """k<1 darker, k>1 lighter."""
    c = rgb(c)
    if k <= 1: return tuple(int(v * k) for v in c)
    return mix(c, (255, 255, 255), min(1.0, k - 1))


# Themes: every film picks one. Roles, not paint: parts ask for "metal", "fuel", "fire" and stay consistent.
THEMES = {
    "navy": dict(bg="#161a3a", bg2="#1d2248", line="#272d5c", floor="#0f1230", floor2="#1a1f45",
                 metal="#8f93b8", metal2="#6b6f96", metal3="#474b70", metal4="#2b2e4d", block="#3d55c8", block2="#2a3b94",
                 cream="#e8dcb4", cream2="#b8a878", accent="#ffd23c", accent2="#3ce8f0", hot="#ff5a3c", ink="#0a0b1c",
                 fuel="#6fd0ff", fuel2="#d8f4ff", fire="#ff9a2c", fire2="#fff0a0", ember="#e2452c", smoke="#7a7f99",
                 copper="#d98a4a", red="#d83a3a", green="#58d878", water="#3a9cf0", white="#f4f4ff"),
    "garage": dict(bg="#3a1f1c", bg2="#47271f", line="#2a1512", floor="#4a2a12", floor2="#5a3416",
                   metal="#a4a4a8", metal2="#7a7a80", metal3="#4c4c54", metal4="#26262c", block="#1c1c24", block2="#101016",
                   cream="#e8d8a8", cream2="#b09c68", accent="#ff8a2c", accent2="#ffd23c", hot="#ff5a3c", ink="#0c0808",
                   fuel="#7ac4f4", fuel2="#e0f4ff", fire="#ff9a2c", fire2="#fff0a0", ember="#e2452c", smoke="#8a8480",
                   copper="#c88a3c", red="#d83a3a", green="#6ad070", water="#3a9cf0", white="#fff8ee"),
    "hangar": dict(bg="#2b3026", bg2="#353b2e", line="#20241c", floor="#23271f", floor2="#30362a",
                   metal="#a8a89c", metal2="#7c7c70", metal3="#50524a", metal4="#2a2c26", block="#8a9a3a", block2="#5c6a24",
                   cream="#e4dcae", cream2="#aca070", accent="#ffd23c", accent2="#7ac4f4", hot="#ff7a2c", ink="#0c0e0a",
                   fuel="#7ac4f4", fuel2="#e0f4ff", fire="#ffa02c", fire2="#fff0a0", ember="#e2552c", smoke="#8a8c80",
                   copper="#c87830", red="#d8443a", green="#8ad060", water="#3a9cf0", white="#f8f8ea"),
    "lab": dict(bg="#0f2a30", bg2="#14363c", line="#0a2024", floor="#0a1e22", floor2="#12303a",
                metal="#a0b4b8", metal2="#728c92", metal3="#44606a", metal4="#22343c", block="#1f8a8a", block2="#125c62",
                cream="#e6e2c0", cream2="#a8a47c", accent="#5cf0c0", accent2="#ffd23c", hot="#ff6a4c", ink="#04100f",
                fuel="#7ad8ff", fuel2="#e0f8ff", fire="#ffa83c", fire2="#fff4b0", ember="#e2552c", smoke="#7c9094",
                copper="#e0904a", red="#e0443c", green="#5ce078", water="#3ab0f0", white="#f0fffa"),
    "steel": dict(bg="#23252b", bg2="#2c2f37", line="#1a1c21", floor="#191b20", floor2="#262930",
                  metal="#b0b4bc", metal2="#868a94", metal3="#565a64", metal4="#2e3038", block="#c8452c", block2="#8a2c1c",
                  cream="#e8e0c4", cream2="#aaa284", accent="#ffb02c", accent2="#5cc8ff", hot="#ff5a3c", ink="#0a0b0e",
                  fuel="#7ac8ff", fuel2="#e4f6ff", fire="#ff9a2c", fire2="#fff0a0", ember="#e2452c", smoke="#8a8e98",
                  copper="#d48a44", red="#d83a3a", green="#62d472", water="#3a9cf0", white="#f6f6fa"),
}


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def lerp(a, b, u): return a + (b - a) * u
def smooth(u): u = clamp(u); return u * u * (3 - 2 * u)
def ease_out(u): u = clamp(u); return 1 - (1 - u) ** 3
def ease_in(u): u = clamp(u); return u ** 3
def ease_io(u): u = clamp(u); return 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2
def back(u, s=1.7): u = clamp(u) - 1; return 1 + (s + 1) * u ** 3 + s * u ** 2          # overshoots, then settles
def pop(u): u = clamp(u); return 0.0 if u <= 0 else 1 + 0.35 * math.sin(u * math.pi) * (1 - u)   # 0 -> ~1.2 -> 1
def ramp(t, t0, d): return clamp((t - t0) / d) if d > 0 else (1.0 if t >= t0 else 0.0)
def rnd(seed, i=0):
    """Deterministic 0..1 hash - never random.random(): frames must be reproducible."""
    x = math.sin(seed * 127.1 + i * 311.7 + 0.5) * 43758.5453
    return x - math.floor(x)


# ---------------------------------------------------------------- camera
class Cam:
    """World camera. key(t, ...) starts a move at time t that lasts `dur` seconds; unchanged values carry on."""
    def __init__(self, x=0.0, y=0.0, zoom=1.0, rot=0.0):
        self.keys = [(-1e9, 0.0, dict(x=x, y=y, zoom=zoom, rot=rot), "io")]
        self.drift = 0.012                 # slow push-in per second inside a hold (the reference creeps about 1 %/s)

    def key(self, t, x=None, y=None, zoom=None, rot=None, dur=0.55, ease="io"):
        last = dict(self.keys[-1][2])
        for k, v in (("x", x), ("y", y), ("zoom", zoom), ("rot", rot)):
            if v is not None: last[k] = float(v)
        self.keys.append((float(t), float(dur), last, ease))
        self.keys.sort(key=lambda k: k[0])
        return self

    def at(self, t):
        cur = dict(self.keys[0][2]); hold_from = 0.0
        for t0, d, tgt, e in self.keys[1:]:
            if t < t0: break
            u = ramp(t, t0, d)
            f = back(u, 1.2) if e == "back" else ease_out(u) if e == "out" else u if e == "lin" else ease_io(u)
            cur = {k: lerp(cur[k], tgt[k], f) for k in cur}
            hold_from = t0 + d
        z = cur["zoom"] * (1 + self.drift * clamp(t - hold_from, 0, 6))
        return cur["x"], cur["y"], z, cur["rot"]


# ---------------------------------------------------------------- canvas
class Canvas:
    """Draw calls in world units. Colours are theme role names ('metal', 'fire') or '#rrggbb'.

    with k.at(x, y, ang, s):   moves/rotates/scales everything drawn inside (nest freely)
    k.world(x, y)              where a local point lands in world units (for labels and BANG! pops)
    """
    def __init__(self, theme="navy"):
        self.pal = dict(THEMES[theme]) if isinstance(theme, str) else dict(theme)
        self.img = Image.new("RGB", (W, H)); self.d = ImageDraw.Draw(self.img)
        self.glowbuf = np.zeros((H, W, 3), np.float32); self.shadebuf = np.ones((H, W), np.float32)
        self.M = np.eye(3); self.stack = []; self.view = np.eye(3); self.zoom = 1.0; self.t = 0.0; self.marks = {}
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self._vig = 1.0 - 0.42 * np.clip((np.hypot((xx - W / 2) / (W * 0.75), (yy - H / 2) / (H * 0.62)) - 0.55) / 0.6, 0, 1)
        self._yy, self._xx = yy, xx

    # -- frame lifecycle
    def begin(self, t, cam, shake=(0, 0)):
        self.t = t; x, y, z, r = cam; self.zoom = z
        c, s = math.cos(math.radians(r)), math.sin(math.radians(r))
        T1 = np.array([[1, 0, W / 2 + shake[0]], [0, 1, H / 2 + shake[1]], [0, 0, 1.0]])
        R = np.array([[z * c, -z * s, 0], [z * s, z * c, 0], [0, 0, 1.0]])
        T2 = np.array([[1, 0, -x], [0, 1, -y], [0, 0, 1.0]])
        self.view = T1 @ R @ T2; self.M = self.view.copy(); self.stack = []
        self.d.rectangle([0, 0, W, H], fill=rgb(self.pal["bg"]))
        self.glowbuf[:] = 0; self.shadebuf[:] = self._vig

    def finish(self):
        """Apply halftone light and glow -> uint8 RGB (H, W, 3)."""
        a = np.asarray(self.img, dtype=np.float32)
        sh = self.shadebuf
        lv = np.floor(np.clip(sh, 0, 1.25) * 4 + _BAY) / 4.0                 # 4 light steps, ordered dither between them
        a = a * np.clip(lv, 0.25, 1.25)[..., None]
        g = self.glowbuf
        if g.any():
            gq = np.floor(np.clip(g, 0, 1) * 5 + _BAY[..., None]) / 5.0      # glow is dithered too: no smooth gradients
            a = a + (255 - a) * np.clip(gq, 0, 1) * 0.92
        return np.clip(a, 0, 255).astype(np.uint8)

    # -- transforms
    class _At:
        def __init__(s, k): s.k = k
        def __enter__(s): return s.k
        def __exit__(s, *a): s.k.M = s.k.stack.pop()

    def at(self, x=0.0, y=0.0, ang=0.0, s=1.0, sx=None, sy=None):
        """ang in degrees, clockwise on screen (y points down)."""
        self.stack.append(self.M)
        c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang)); sx = s if sx is None else sx; sy = s if sy is None else sy
        self.M = self.M @ np.array([[c * sx, -sn * sy, x], [sn * sx, c * sy, y], [0, 0, 1.0]])
        return Canvas._At(self)

    def _dev(self, pts):
        P = np.asarray(pts, dtype=np.float64).reshape(-1, 2)
        Q = P @ self.M[:2, :2].T + self.M[:2, 2]
        return Q

    def world(self, x, y):
        """Local point -> world units (undo the camera). Use for label anchors."""
        q = self.M @ np.array([x, y, 1.0]); w = np.linalg.inv(self.view) @ q
        return float(w[0]), float(w[1])

    def screen(self, x, y):
        """Local point -> world-canvas pixels (0..180, 0..320)."""
        q = self.M @ np.array([x, y, 1.0]); return float(q[0]), float(q[1])

    @property
    def scale(self):
        return float(math.sqrt(abs(np.linalg.det(self.M[:2, :2]))))

    def mark(self, name, x, y):
        """Remember where a local point is on screen this frame - labels and BANG! pops attach to marks by name."""
        self.marks[name] = self.screen(x, y)

    def cover(self, pts, fill, amount, line=None):
        """A casing panel that dissolves pixel by pixel as the cutaway opens. amount = s.cut (0 closed, 1 gone)."""
        if amount >= 0.995: return
        if amount <= 0.005: return self.poly(pts, fill, line)
        q = self._dev(pts); m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon([(float(x), float(y)) for x, y in q], fill=255)
        keep = (np.asarray(m) > 0) & (_BAY * 0.94 + 0.03 > amount)
        a = np.asarray(self.img).copy(); a[keep] = self.col(fill); self.img.paste(Image.fromarray(a)); self.d = ImageDraw.Draw(self.img)

    def col(self, c):
        if c is None: return None
        if isinstance(c, str) and not c.startswith("#"): c = self.pal[c]
        return rgb(c)

    # -- primitives (all local units)
    def poly(self, pts, fill=None, line=None, lw=1):
        q = self._dev(pts)
        if q[:, 0].max() < -4 or q[:, 0].min() > W + 4 or q[:, 1].max() < -4 or q[:, 1].min() > H + 4: return
        xy = [(float(x), float(y)) for x, y in q]
        if fill is not None: self.d.polygon(xy, fill=self.col(fill))
        if line is not None: self.d.line(xy + [xy[0]], fill=self.col(line), width=max(1, int(round(lw))))

    def box(self, cx, cy, w, h, fill=None, line=None, ang=0.0, lw=1):
        """Rectangle centred on (cx, cy)."""
        hw, hh = w / 2, h / 2; c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        pts = [(cx + x * c - y * s, cy + x * s + y * c) for x, y in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
        self.poly(pts, fill, line, lw)

    def rect(self, x, y, w, h, fill=None, line=None, lw=1):
        """Rectangle from its top-left corner."""
        self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], fill, line, lw)

    def circle(self, cx, cy, r, fill=None, line=None, lw=1, n=None, a0=0.0, a1=360.0):
        """Disc, or a pie slice when a0/a1 (degrees) are given."""
        n = n or int(clamp(r * self.scale * 1.6, 8, 48)); full = abs(a1 - a0) >= 360
        ang = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + (0 if full else 1))]
        pts = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in ang]
        if not full: pts.append((cx, cy))
        self.poly(pts, fill, line, lw)

    def ring(self, cx, cy, r_out, r_in, fill, line=None, a0=0.0, a1=360.0, n=None):
        """Annulus or arc band between two radii."""
        n = n or int(clamp(r_out * self.scale * 1.6, 10, 56))
        A = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
        outer = [(cx + r_out * math.cos(a), cy + r_out * math.sin(a)) for a in A]
        inner = [(cx + r_in * math.cos(a), cy + r_in * math.sin(a)) for a in reversed(A)]
        self.poly(outer + inner, fill, line)

    def line(self, pts, col, lw=1):
        q = self._dev(pts); xy = [(float(x), float(y)) for x, y in q]
        self.d.line(xy, fill=self.col(col), width=max(1, int(round(lw * self.scale))))

    def thick(self, x0, y0, x1, y1, w, fill, line=None):
        """A bar from point to point with real width (rods, links, levers)."""
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) or 1e-6; nx, ny = -dy / L * w / 2, dx / L * w / 2
        self.poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], fill, line)

    def dot(self, x, y, col, size=1):
        qx, qy = self.screen(x, y); s = max(1, int(round(size * self.scale)))          # particles grow with the zoom, like everything else
        x0, y0 = int(round(qx - s / 2)), int(round(qy - s / 2))
        if -s <= x0 < W and -s <= y0 < H: self.d.rectangle([x0, y0, x0 + s - 1, y0 + s - 1], fill=self.col(col))

    def dashed(self, x0, y0, x1, y1, col, dash=3, gap=2):
        L = math.hypot(x1 - x0, y1 - y0); n = int(L // (dash + gap)) + 1
        for i in range(n):
            a = i * (dash + gap) / L if L else 0; b = min(1, (i * (dash + gap) + dash) / L) if L else 0
            if a >= 1: break
            self.line([(lerp(x0, x1, a), lerp(y0, y1, a)), (lerp(x0, x1, b), lerp(y0, y1, b))], col)

    # -- light
    def glow(self, x, y, r, col="fire2", power=1.0):
        """Additive dithered light blob (flashes, fire, hot metal, sparks). r in local units."""
        if power <= 0.01: return
        qx, qy = self.screen(x, y); R = r * self.scale
        x0, x1 = int(max(0, qx - R)), int(min(W, qx + R + 1)); y0, y1 = int(max(0, qy - R)), int(min(H, qy + R + 1))
        if x1 <= x0 or y1 <= y0: return
        d = np.hypot(self._xx[y0:y1, x0:x1] - qx, self._yy[y0:y1, x0:x1] - qy) / max(R, 1e-3)
        f = np.clip(1 - d, 0, 1) ** 1.6 * power
        c = np.array(self.col(col), np.float32) / 255.0
        self.glowbuf[y0:y1, x0:x1] += f[..., None] * c

    def shadow(self, x, y, rx, ry, depth=0.45):
        """Halftone contact shadow (ellipse) - put one under the machine."""
        qx, qy = self.screen(x, y); RX, RY = rx * self.scale, ry * self.scale
        d = np.hypot((self._xx - qx) / max(RX, 1e-3), (self._yy - qy) / max(RY, 1e-3))
        self.shadebuf *= 1 - depth * np.clip(1.15 - d, 0, 1)

    def light(self, x, y, r, amount=0.3):
        """Halftone pool of light on the wall/floor (brightens instead of glowing)."""
        qx, qy = self.screen(x, y); R = r * self.scale
        d = np.hypot(self._xx - qx, self._yy - qy) / max(R, 1e-3)
        self.shadebuf += amount * np.clip(1 - d, 0, 1)

    # -- procedural particles (pure functions of time)
    def gas(self, x, y, w, h, n, col, seed=1, jitter=1.0, size=1, col2=None, speed=1.0):
        """n square dots milling about inside a local rectangle (fuel-air charge, steam, coolant, electrons at rest)."""
        t = self.t * speed
        for i in range(int(n)):
            px = x + (rnd(seed, i) * 0.9 + 0.05) * w + math.sin(t * (2 + rnd(seed, i + 50) * 3) + i) * jitter
            py = y + (rnd(seed + 7, i) * 0.9 + 0.05) * h + math.cos(t * (2 + rnd(seed, i + 90) * 3) + i * 1.7) * jitter
            px = clamp(px, x + 0.5, x + w - 0.5); py = clamp(py, y + 0.5, y + h - 0.5)
            self.dot(px, py, col2 if (col2 and i % 3 == 0) else col, size)

    def burst(self, x, y, age, n=10, speed=30, col="smoke", seed=1, ang=0.0, spread=60, life=0.6, gravity=0.0, size=2, col2=None):
        """Particles thrown from a point `age` seconds ago (exhaust puff, sparks, chips, droplets). ang: degrees, 0 = +x."""
        if age < 0 or age > life: return
        u = age / life
        for i in range(int(n)):
            a = math.radians(ang + (rnd(seed, i) - 0.5) * spread); v = speed * (0.4 + 0.6 * rnd(seed + 3, i))
            d = v * life * (1 - (1 - u) ** 2) * 0.5
            px = x + math.cos(a) * d; py = y + math.sin(a) * d + gravity * age * age
            if rnd(seed + 9, i) < u * 0.8: continue                       # they die off one by one
            self.dot(px, py, col2 if (col2 and i % 2) else col, max(1, size * (1 - 0.5 * u)))

    def stream(self, pts, n=8, phase=0.0, col="fuel", size=1, col2=None):
        """Dots travelling along a polyline; phase 0..1 loops (flow in pipes, current in wires, belts, chains)."""
        P = np.asarray(pts, dtype=np.float64); seg = np.hypot(*np.diff(P, axis=0).T); L = seg.sum()
        if L <= 0: return
        cum = np.concatenate([[0], np.cumsum(seg)])
        for i in range(int(n)):
            s = ((i / n + phase) % 1.0) * L; j = int(np.searchsorted(cum, s, side="right") - 1); j = min(j, len(seg) - 1)
            u = (s - cum[j]) / seg[j] if seg[j] else 0
            self.dot(lerp(P[j, 0], P[j + 1, 0], u), lerp(P[j, 1], P[j + 1, 1], u), col2 if (col2 and i % 2) else col, size)

    def flame(self, x, y, ang, length, power=1.0, seed=1):
        """A flickering pixel flame / jet (exhaust flame, burner, afterburner). ang degrees, 0 = +x."""
        if power <= 0.02: return
        t = self.t
        with self.at(x, y, ang):
            L = length * power * (0.8 + 0.2 * math.sin(t * 40 + seed))
            for i, (c, k) in enumerate((("ember", 1.0), ("fire", 0.72), ("fire2", 0.42))):
                w = (2.2 - i * 0.6) * (0.9 + 0.2 * rnd(seed + i, int(t * 30)))
                self.poly([(0, -w), (L * k * 0.6, -w * 0.7), (L * k, 0), (L * k * 0.6, w * 0.7), (0, w)], c)
            self.glow(L * 0.4, 0, L * 0.9, "fire", 0.5 * power)

    # -- backdrop
    def backdrop(self, kind="brick", floor_y=96, parallax=0.5):
        """Wall + floor behind the machine. kind: brick | panel | grid | plain. Call first in every frame."""
        p = self.pal; vx, vy = self.view[0, 2] - W / 2, self.view[1, 2] - H / 2; z = self.zoom
        ox, oy = vx * parallax, vy * parallax; zz = 1 + (z - 1) * parallax
        d = self.d; d.rectangle([0, 0, W, H], fill=rgb(p["bg"]))
        cx, cy = W / 2 + ox, H / 2 + oy
        if kind == "brick":
            bw, bh = 34 * zz, 15 * zz; r0 = int((0 - cy) // bh) - 1
            for r in range(r0, r0 + int(H // bh) + 3):
                yy = cy + r * bh; d.line([(0, yy), (W, yy)], fill=rgb(p["line"]))
                off = (bw / 2 if r % 2 else 0); c0 = int((0 - cx - off) // bw) - 1
                for c in range(c0, c0 + int(W // bw) + 3):
                    xx = cx + off + c * bw; d.line([(xx, yy), (xx, yy + bh)], fill=rgb(p["line"]))
                    if rnd(r * 13.1, c) > 0.72: d.rectangle([xx + 1, yy + 1, xx + bw - 1, yy + bh - 1], fill=rgb(p["bg2"]))
        elif kind == "panel":
            bw = 12 * zz; c0 = int((0 - cx) // bw) - 1
            for c in range(c0, c0 + int(W // bw) + 3):
                xx = cx + c * bw; d.line([(xx, 0), (xx, H)], fill=rgb(p["line"]))
                if c % 2: d.rectangle([xx + 1, 0, xx + bw - 1, H], fill=rgb(p["bg2"]))
        elif kind == "grid":
            g = 20 * zz; c0 = int((0 - cx) // g) - 1; r0 = int((0 - cy) // g) - 1
            for c in range(c0, c0 + int(W // g) + 3): d.line([(cx + c * g, 0), (cx + c * g, H)], fill=rgb(p["line"]))
            for r in range(r0, r0 + int(H // g) + 3): d.line([(0, cy + r * g), (W, cy + r * g)], fill=rgb(p["line"]))
        fy = self.view[1, 1] * floor_y + self.view[1, 2]                      # floor line follows the real camera
        if fy < H:
            d.rectangle([0, fy, W, H], fill=rgb(p["floor"])); d.rectangle([0, fy, W, fy + max(1, 2 * z)], fill=rgb(p["floor2"]))
            for i in range(1, 7):
                yy = fy + (i * i) * 3.2 * z
                if yy < H: d.line([(0, yy), (W, yy)], fill=rgb(p["floor2"]))


def upscale(a, k):
    return np.repeat(np.repeat(a, k, axis=0), k, axis=1)
