"""pixelkit.hud - the pixel-font overlay: speed chip, title card, caption box, chapter badge, labels with leader lines,
BANG! pops, X2 flash, gauge and cycle strip. Drawn at 270x480 (one HUD pixel = 4 video pixels), 8x8 font cell.
Created by TechCM.
"""
import json, math
from pathlib import Path
import numpy as np
from .core import HW, HH, rgb, clamp, pop, mix

_F = None


def _font():
    global _F
    if _F is None:
        p = Path(__file__).resolve().parents[2] / "assets" / "font8.json"
        G = json.loads(p.read_text())["glyphs"]; _F = {}
        for ch, hx in G.items():
            rows = [int(hx[i:i + 2], 16) for i in range(0, 16, 2)]
            _F[ch] = np.array([[(r >> (7 - x)) & 1 for x in range(8)] for r in rows], dtype=bool)
    return _F


def clean(s):
    """The font is ASCII capitals: fold anything else so text never renders as blanks."""
    s = str(s).upper().replace("…", "...").replace("’", "'").replace("“", '"').replace("”", '"').replace("—", "-").replace("–", "-")
    F = _font()
    return "".join(ch if ch in F else "?" for ch in s)


class Hud:
    def __init__(self):
        self.a = np.zeros((HH, HW, 4), np.uint8)

    def clear(self): self.a[:] = 0

    # -- low level
    def rect(self, x, y, w, h, col, alpha=255):
        x0, y0, x1, y1 = int(max(0, x)), int(max(0, y)), int(min(HW, x + w)), int(min(HH, y + h))
        if x1 > x0 and y1 > y0: self.a[y0:y1, x0:x1, :3] = rgb(col); self.a[y0:y1, x0:x1, 3] = alpha

    def frame(self, x, y, w, h, fill="#101018", border="#f4f4ff", t=1, alpha=235):
        self.rect(x, y, w, h, border); self.rect(x + t, y + t, w - 2 * t, h - 2 * t, fill, alpha)

    def text(self, s, x, y, col="#ffffff", scale=1, align="l", shadow="#000000"):
        """8x8 cells. align l | c | r about x. Returns the width drawn."""
        s = clean(s); F = _font(); w = len(s) * 8 * scale
        x = int(round(x - (w / 2 if align == "c" else w if align == "r" else 0))); y = int(round(y)); c = rgb(col)
        for pas, (dx, dy, cc) in enumerate(((scale, scale, rgb(shadow) if shadow else None), (0, 0, c))):
            if cc is None: continue
            for i, ch in enumerate(s):
                g = F[ch]
                if scale > 1: g = np.repeat(np.repeat(g, scale, 0), scale, 1)
                gx, gy = x + i * 8 * scale + dx, y + dy; gh, gw = g.shape
                x0, y0, x1, y1 = max(0, gx), max(0, gy), min(HW, gx + gw), min(HH, gy + gh)
                if x1 <= x0 or y1 <= y0: continue
                m = g[y0 - gy:y1 - gy, x0 - gx:x1 - gx]; reg = self.a[y0:y1, x0:x1]
                reg[m, 0], reg[m, 1], reg[m, 2], reg[m, 3] = cc[0], cc[1], cc[2], 255
        return w

    def line(self, x0, y0, x1, y1, col, dash=0):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1; c = rgb(col)
        for i in range(n):
            if dash and (i // dash) % 2: continue
            u = i / max(1, n - 1); x, y = int(round(x0 + (x1 - x0) * u)), int(round(y0 + (y1 - y0) * u))
            if 0 <= x < HW and 0 <= y < HH: self.a[y, x, :3] = c; self.a[y, x, 3] = 255

    # -- the fixed elements of the format
    def chip(self, mode, label, pal):
        """Top-left speed chip. mode: real | slowing | slow."""
        col = pal["hot"] if mode == "real" else pal["accent2"]
        icon = "▶" if mode == "real" else "‖"; s = icon + clean(label); w = len(s) * 8 + 6
        self.frame(10, 28, w, 13, "#0c0c14", col); self.text(s, 13, 31, col, shadow=None)

    def x2(self, u, pal):
        """Top-right 'X2' flash when the speed doubles; u = 0..1 over its life."""
        if 0 <= u < 1 and (u < 0.6 or int(u * 20) % 2 == 0):
            self.text("X2", HW - 12, 28, pal["accent"], scale=2, align="r")

    def title(self, lines, stat, u, pal, y=46):
        """Title card: 2-3 lines at double size, the key line in the accent colour; optional stat lines under it."""
        if u <= 0: return
        s = pop(u); lines = [clean(l) for l in lines]; bw = max(len(l) for l in lines) * 16 + 12; bh = len(lines) * 19 + 8
        bw = min(bw, HW - 8); x = (HW - bw) // 2; yy = int(y + (1 - s) * 6)
        self.frame(x, yy, bw, bh, "#0a0a12", pal["white"], 1, 245)
        key = max(range(len(lines)), key=lambda i: (i == 1 and len(lines) > 2, -abs(i - 1)))
        for i, l in enumerate(lines):
            self.text(l, HW // 2, yy + 5 + i * 19, pal["accent"] if i == key else pal["white"], scale=2, align="c")
        if stat and u > 0.25:
            st = [clean(l) for l in stat]; sw = max(len(l) for l in st) * 8 + 8; sy = yy + bh + 3
            self.frame((HW - sw) // 2, sy, sw, len(st) * 10 + 5, "#0a0a12", pal["cream2"], 1, 235)
            for i, l in enumerate(st): self.text(l, HW // 2, sy + 3 + i * 10, pal["accent"] if i == len(st) - 1 else pal["white"], align="c", shadow=None)

    def caption(self, lines, u, pal, y=58, typed=1.0):
        """Caption box under the chip: line 1 white, line 2 accent. typed<1 reveals letters like a typewriter."""
        if u <= 0 or not lines: return
        lines = [clean(l) for l in lines][:2]; total = sum(len(l) for l in lines); show = int(math.ceil(total * clamp(typed)))
        bw = max(len(l) for l in lines) * 8 + 10; bh = len(lines) * 10 + 7; x = (HW - bw) // 2
        self.frame(x, y, bw, bh, "#0a0a12", pal["white"], 1, 240)
        for i, l in enumerate(lines):
            vis = l[:max(0, show)]; show -= len(l)
            self.text(vis, x + 5, y + 4 + i * 10, pal["accent"] if i == 1 else pal["white"], shadow=None)

    def badge(self, n, text, u, pal):
        """Bottom-left chapter badge: number in an accent square + short name."""
        if u <= 0: return
        text = clean(text); w = 16 + len(text) * 8 + 8; x = int(12 - (1 - pop(u)) * 20); y = 422
        self.frame(x, y, w, 15, "#0a0a12", pal["white"]); self.rect(x + 1, y + 1, 13, 13, pal["accent"])
        self.text(str(n), x + 4, y + 4, "#0a0a12", shadow=None); self.text(text, x + 18, y + 4, pal["white"], shadow=None)

    def label(self, text, ax, ay, dx, dy, u, pal, col=None):
        """Small boxed label at (ax+dx, ay+dy) HUD px with a leader line to its anchor (ax, ay)."""
        if u <= 0: return
        text = clean(text); col = col or pal["white"]; w = len(text) * 8 + 5; h = 12
        lx = int(clamp(ax + dx - (w if dx < 0 else 0), 2, HW - w - 2)); ly = int(clamp(ay + dy - h / 2, 2, HH - h - 2))
        ex = lx + (w if dx < 0 else 0); ey = ly + h // 2
        uu = clamp(u * 2); self.line(ax, ay, ax + (ex - ax) * uu, ay + (ey - ay) * uu, col)
        self.rect(ax - 1, ay - 1, 3, 3, col)
        if u > 0.5: self.frame(lx, ly, w, h, "#0a0a12", col); self.text(text, lx + 3, ly + 2, col, shadow=None)

    def bang(self, text, x, y, age, pal, life=0.55):
        """Comic pop text at an event: scales in, wobbles, blinks out."""
        if age < 0 or age > life: return
        u = age / life
        if u > 0.75 and int(u * 40) % 2: return
        sc = 2 if u > 0.06 else 1; oy = -int(6 * min(1, u * 4))
        text = clean(text); w = len(text) * 8 * sc; xx = clamp(x, w / 2 + 2, HW - w / 2 - 2)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)): self.text(text, xx + dx, y + oy + dy, "#3a1400", scale=sc, align="c", shadow=None)
        self.text(text, xx, y + oy, pal["accent"] if u > 0.12 else pal["white"], scale=sc, align="c", shadow=None)

    def gauge(self, value, vmax, pal, unit="RPM", redline=0.85, x=236, y=434, r=21):
        """Round dial bottom-right with a needle and the number."""
        yy, xx = np.ogrid[-r:r + 1, -r:r + 1]; d = np.hypot(xx, yy); x0, y0 = x - r, y - r
        reg = self.a[y0:y0 + 2 * r + 1, x0:x0 + 2 * r + 1]
        reg[d <= r] = (*rgb("#0a0a12"), 240); reg[(d <= r) & (d > r - 1.5)] = (*rgb(pal["white"]), 255)
        for i in range(11):
            a = math.radians(150 + 240 * i / 10); c = pal["hot"] if i / 10 >= redline else pal["white"]
            self.line(x + (r - 4) * math.cos(a), y + (r - 4) * math.sin(a), x + (r - 2.5) * math.cos(a), y + (r - 2.5) * math.sin(a), c)
        f = clamp(value / vmax if vmax else 0); a = math.radians(150 + 240 * f)
        self.line(x, y, x + (r - 5) * math.cos(a), y + (r - 5) * math.sin(a), pal["hot"] if f >= redline else pal["accent"])
        v = int(round(value / 25.0) * 25) if vmax > 2000 else int(round(value)); s = str(v) if v < 10000 else f"{v / 1000:.1f}K"
        self.text(s[:5], x, y + 6, pal["hot"] if f >= redline else pal["white"], align="c", shadow=None)
        self.text(unit[:4], x, y - 13, pal["cream2"], align="c", shadow=None)

    def strip(self, cells, active, u, pal, title=None, y=398, pulse=0.0, colors=None):
        """Cycle strip above the badge: the steps of one cycle (firing order, strokes, commutation), current one lit."""
        if u <= 0 or not cells: return
        cells = [clean(c) for c in cells]; n = len(cells); wcell = max(len(c) for c in cells) * 8 + 6
        wcell = min(wcell, (HW - 24) // n); w = wcell * n + 2; x = 12; h = 15
        self.frame(x, y, w, h, "#0a0a12", pal["white"])
        if title: self.text(title, x + 1, y - 9, pal["cream2"], shadow=None)
        for i, c in enumerate(cells):
            cx = x + 1 + i * wcell; on = (i == active)
            if on: self.rect(cx, y + 1, wcell, h - 2, mix(colors[i] if colors else pal["accent"], "#ffffff", 0.5 * pulse))
            self.text(c[:max(1, (wcell - 2) // 8)], cx + wcell // 2, y + 4, "#0a0a12" if on else (colors[i] if colors else pal["cream2"]), align="c", shadow=None)

    def handle(self, text, pal, y=340):
        """Faint channel handle - only when the user asks for one."""
        if text: self.text(text, 12, y, mix(pal["white"], pal["bg"], 0.55), shadow=None)


def composite(world_rgb, hud_rgba):
    """world (320,180,3) + hud (480,270,4) -> (960,540,3) uint8."""
    base = np.repeat(np.repeat(world_rgb, 3, axis=0), 3, axis=1)
    h = np.repeat(np.repeat(hud_rgba, 2, axis=0), 2, axis=1)
    a = h[..., 3:4].astype(np.uint16)
    out = (base.astype(np.uint16) * (255 - a) + h[..., :3].astype(np.uint16) * a + 127) // 255
    return out.astype(np.uint8)
