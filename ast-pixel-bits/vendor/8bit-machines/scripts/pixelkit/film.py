"""pixelkit.film - Show: the whole 8-bit explainer format in one object.

A Show lays out the fixed structure (real-speed hook -> SLOWING -> slow-motion chapters that double in speed -> real
speed -> rev-up finale), runs one clock for picture and sound, draws the HUD, synthesizes the soundtrack from the
machine's own events, and renders 1080x1920 at 30 fps. A film file only describes the machine and its chapters.
Created by TechCM.
"""
import math, os, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
from . import core, synth
from .core import W, H, HW, HH, CW, CH, OW, OH, FPS, Canvas, Cam, clamp, ramp, ease_io, smooth, rnd
from .hud import Hud, composite, clean
from .clock import Clock, Track

BAR = 10.0 / 3.0                      # one bar = 3.333 s (72 BPM): 6 bars = 20 s, 12 = 40 s, 36 = 2 min
LENGTHS = {20: 6, 40: 12, 120: 36}


def ffmpeg():
    f = shutil.which("ffmpeg")
    if f: return f
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        sys.exit("ffmpeg not found (run scripts/doctor.py)")


_SHOW = None                           # the film being rendered; worker processes inherit it by fork (film files may hold lambdas, which cannot be pickled)


def _chunk(a, b, path): return _SHOW._render_range(a, b, path)


class State:
    """What the machine-drawing function receives every frame."""
    def __init__(s, show, t):
        s.show = show; s.t = t; ck = show.clock
        s.rev = ck.rev(t) + show.rev0; s.ang = s.rev * 360.0; s.rad = s.rev * math.tau
        s.scale = ck.scale_at(t); s.rpm = ck.rpm_at(t); s.slow = s.scale < 0.5
        seg = show.seg_at(t); s.kind = seg["kind"]; s.chapter = seg["index"]; s.name = seg.get("name", "")
        s.tin = t - seg["t0"]; s.u = clamp(s.tin / max(1e-6, seg["t1"] - seg["t0"]))
        s.cut = show.cut_at(t)            # 0 = closed casing (outside view), 1 = cutaway fully open

    def since(s, name): return s.show.tracks[name].since(s.t)
    def flash(s, name, decay=0.10): return math.exp(-s.since(name) / decay)
    def count(s, name): return s.show.tracks[name].index(s.t) + 1
    def rate(s, name): return s.show.tracks[name].rate(s.t)
    def cyc(s, period=1.0, offset=0.0): return ((s.rev - offset) / period) % 1.0


class Show:
    def __init__(self, title, stat=None, theme="navy", backdrop="brick", length=20, rpm_real=3000, rpm_idle=800, rpm_max=None,
                 per_rev=1.0, unit="RPM", gauge_max=None, finale="NOW... FLOOR IT", handle=None, voice=None, timing=None,
                 floor_y=96, hook_cam=None, beats_per_bar=4, workdir=None):
        self.title = [title] if isinstance(title, str) else list(title); self.stat = [stat] if isinstance(stat, str) else (list(stat) if stat else None)
        self.theme = theme; self.pal = dict(core.THEMES[theme]); self.backdrop = backdrop; self.floor_y = floor_y
        self.length = length; self.rpm_real = rpm_real; self.rpm_idle = rpm_idle; self.rpm_max = rpm_max or rpm_real
        self.per_rev = per_rev; self.unit = unit; self.gauge_max = gauge_max or self.rpm_max * 1.15; self.finale = finale
        if timing is not None and hasattr(timing, "s"): timing = [(x.start, x.end) for x in timing.s]     # a Timing object or [(start, end), ...]
        self.handle = handle; self.voice = voice; self.timing = timing; self.beats_per_bar = beats_per_bar
        self.chapters = []; self._events = []; self._drones = []; self._strip = None; self._draw = None; self.tracks = {}
        self.hook_cam = dict(x=0, y=0, zoom=1.0, rot=0); self.hook_cam.update(hook_cam or {})
        self.dir = Path(workdir or Path(sys.argv[0]).resolve().parent); self.built = False; self.anchors = {}
        self.show_gauge = True; self.cam = None

    # ---------------------------------------------------------------- describing the film
    def chapter(self, name, caption, bars=1, speed=None, cam=None, cam2=None, labels=None, say=None, bang=True, strip=True):
        """One step of the explanation.
        name     badge text, 2-3 words ("ONE CRANKPIN")
        caption  one or two short lines; the second line is drawn in the accent colour
        bars     length in bars (sound mode). In voice mode the length comes from the sentences in `say`
        speed    None = automatic (slow, slow, then doubling, last chapter real) | 1, 2, 4, 8 = multiples of the base
                 slow motion | "real"
        cam      dict(x, y, zoom, rot) - where the camera goes at the start of the chapter; cam2 = (fraction, dict) for a
                 second move inside it
        labels   [("TEXT", anchor, (dx, dy)), ...] anchor = a name set with k.mark() while drawing, or (world_x, world_y);
                 (dx, dy) = where the label box sits relative to the anchor, in HUD pixels
        say      voice mode: index (or (first, last)) of the voiceover sentence(s) this chapter covers
        """
        cap = [caption] if isinstance(caption, str) else list(caption)
        self.chapters.append(dict(name=name, caption=cap, bars=bars, speed=speed, cam=cam, cam2=cam2, labels=labels or [], say=say, bang=bang, strip=strip))
        return self

    def event(self, name, every=1.0, offset=0.0, sound="bang", gain=1.0, pan=0.0, pop=None, at=None, shake=1.0):
        """Something that happens once every `every` revolutions, first at `offset` revolutions.
        sound: bang thud tick clunk puff hiss zap glug ping whoosh, or None. pop: comic text shown in slow motion ("BANG!").
        at: anchor name or (world_x, world_y) for the pop. shake: camera kick per event (0 = none)."""
        self._events.append(dict(name=name, every=every, offset=offset, sound=sound, gain=gain, pan=pan, pop=pop, at=at, shake=shake))
        return self

    def drone(self, mult=1.0, gain=0.25, wave="saw", pan=0.0):
        """Continuous tone at mult x revolutions per second - audible only near real speed (motor whine, turbine)."""
        self._drones.append(dict(mult=mult, gain=gain, wave=wave, pan=pan)); return self

    def strip(self, cells, every=1.0, offset=0.0, title=None, colors=None):
        """Cycle strip: the named steps of one cycle of `every` revolutions; the current step lights up."""
        self._strip = dict(cells=list(cells), every=every, offset=offset, title=title, colors=colors); return self

    def machine(self, fn):
        """Decorator for the function that draws one frame of the machine: fn(k, s) - k = Canvas, s = State."""
        self._draw = fn; return fn

    # ---------------------------------------------------------------- layout
    def build(self):
        if self.built: return self
        ch = self.chapters
        if not ch: sys.exit("add at least two chapters with show.chapter(...)")
        # speeds: explicit or automatic (60 % at base slow motion, then doubling, last chapter real)
        auto = [c for c in ch if c["speed"] is None]
        if auto:
            auto[-1]["speed"] = "real" if len(ch) > 1 else 1
            slow = auto[:-1] if len(ch) > 1 else []; hold = max(1, math.ceil(len(slow) * 0.6)); m = 1
            for i, c in enumerate(slow):
                if i >= hold: m *= 2
                c["speed"] = m
        base_rate = self.rpm_idle / 60.0 * self.per_rev                       # main events per second at idle, real speed
        self.s0 = min(0.5, (self.beats_per_bar / BAR) / base_rate)             # base slow motion: 4 events per bar
        segs = []; t = 0.0
        if self.timing:                                                        # voice mode: sentences set the lengths
            T = self.timing; first = lambda c: (c["say"][0] if isinstance(c["say"], (tuple, list)) else c["say"])
            for i, c in enumerate(ch):
                if c["say"] is None: sys.exit(f"voice mode: chapter {i + 1} needs say=<sentence index>")
            starts = [T[first(c)][0] for c in ch]; end_voice = T[-1][1]
            segs.append(dict(kind="hook", index=-1, t0=0.0, t1=starts[0]))
            for i, c in enumerate(ch):
                segs.append(dict(kind="chapter", index=i, name=c["name"], t0=starts[i], t1=starts[i + 1] if i + 1 < len(ch) else end_voice + 0.25))
            segs.append(dict(kind="finale", index=len(ch), t0=segs[-1]["t1"], t1=segs[-1]["t1"] + 2.4))
        else:
            segs.append(dict(kind="hook", index=-1, t0=0.0, t1=BAR)); t = BAR
            for i, c in enumerate(ch):
                segs.append(dict(kind="chapter", index=i, name=c["name"], t0=t, t1=t + c["bars"] * BAR)); t += c["bars"] * BAR
            segs.append(dict(kind="finale", index=len(ch), t0=t, t1=t + BAR))
        self.segs = segs; self.dur = segs[-1]["t1"]; self.nframes = int(round(self.dur * FPS))
        # clock
        ck = Clock(self.dur); hook = segs[0]; hl = hook["t1"] - hook["t0"]; self.slow_t = hook["t1"] - min(1.0, hl * 0.3)
        ck.set_rpm(0, self.slow_t, self.rpm_real); ck.set_rpm(self.slow_t, hook["t1"], self.rpm_real, self.rpm_idle)
        ck.set_rpm(hook["t1"], self.dur, self.rpm_idle); ck.set_scale(0, self.slow_t, 1.0)
        first_scale = self._scale_of(ch[0]); ck.set_scale(self.slow_t, hook["t1"], first_scale, ramp=hook["t1"] - self.slow_t)
        prev = first_scale; self.x2_times = []; self.real_times = []; self.reslow_times = []
        for sg in segs[1:-1]:
            sc = self._scale_of(ch[sg["index"]]); sg["scale"] = sc
            ck.set_scale(sg["t0"], sg["t1"], sc, ramp=0.5 if sc >= 1 else 0.12)
            if sc >= 1 and prev < 1: self.real_times.append(sg["t0"])
            elif sc > prev * 1.5: self.x2_times.append(sg["t0"])
            elif sc < prev * 0.7: self.reslow_times.append(sg["t0"])            # a new act drops back into slow motion
            prev = sc
        fin = segs[-1]; ck.set_scale(fin["t0"], fin["t1"] + 1, 1.0, ramp=0.4 if prev < 1 else 0)
        if prev < 1: self.real_times.append(fin["t0"])
        ck.set_rpm(fin["t0"], fin["t1"] + 1, self.rpm_idle, self.rpm_max, curve=1.6)
        self.clock = ck.build()
        cyc = 1.0 / self.per_rev; self.rev0 = (-ck.rev(hook["t1"])) % cyc      # the main event lands exactly on the first chapter's first frame
        for e in self._events:
            self.tracks[e["name"]] = Track(e["name"], ck.times(e["every"], e["offset"] - self.rev0, 0, self.dur), e["sound"], e["gain"], e["pan"], e["pop"], e["at"], e["shake"])
        # camera
        cam = Cam(**self.hook_cam); cam.drift = 0.010
        for sg in segs[1:-1]:
            c = ch[sg["index"]]
            if c["cam"]: cam.key(sg["t0"] - 0.12, dur=0.6, ease="back" if c["cam"].get("zoom", 1) > 1.5 else "io", **{k: v for k, v in c["cam"].items() if k in ("x", "y", "zoom", "rot")})
            if c["cam2"]: f, d = c["cam2"]; cam.key(sg["t0"] + f * (sg["t1"] - sg["t0"]), dur=d.get("dur", 0.5), **{k: v for k, v in d.items() if k in ("x", "y", "zoom", "rot")})
        hc = self.hook_cam; cam.key(fin["t0"] - 0.1, x=hc["x"], y=hc["y"], zoom=hc["zoom"] * 0.94, rot=hc["rot"], dur=1.2)
        self.cam = cam; self.built = True
        return self

    def _scale_of(self, c):
        sp = c["speed"]
        if sp == "real": return 1.0
        sc = self.s0 * float(sp)
        return 1.0 if sc >= 0.7 else sc

    def seg_at(self, t):
        for sg in self.segs:
            if t < sg["t1"]: return sg
        return self.segs[-1]

    def when(self, chapter, frac=0.0):
        """Video time at a fraction of chapter number `chapter` (1-based) - for extra show.cam.key(...) moves."""
        sg = self.segs[chapter]; return sg["t0"] + frac * (sg["t1"] - sg["t0"])

    def cut_at(self, t):
        hook, fin = self.segs[0], self.segs[-1]
        a = smooth(ramp(t, self.slow_t - 0.15, hook["t1"] - self.slow_t + 0.25))
        b = smooth(ramp(t, fin["t0"] + 0.15, 0.9))
        return clamp(a - b)

    @staticmethod
    def slow_label(scale):
        n = 1.0 / scale
        if n >= 9.5: return f"SLOW-MO 1/{int(round(n))}"
        return f"SLOW-MO 1/{n:.1f}".replace(".0", "")

    # ---------------------------------------------------------------- one frame
    def frame(self, fi, canvas=None, hud=None):
        self.build(); t = fi / FPS; k = canvas or Canvas(self.theme); h = hud or Hud(); pal = self.pal
        s = State(self, t); sg = self.seg_at(t)
        # camera shake from events
        sx = sy = 0.0
        for tr in self.tracks.values():
            if not tr.shake: continue
            for i, age in tr.recent(t, 0.22):
                a = 1.5 * tr.shake * math.exp(-age / 0.06) / (1 + tr.rate(t) / 14.0); ang = rnd(i * 1.37, 3) * math.tau
                sx += a * math.cos(ang); sy += a * math.sin(ang)
        sx, sy = clamp(sx, -2.5, 2.5), clamp(sy, -2.5, 2.5)
        cx, cy, cz, cr = self.cam.at(t); k.begin(t, (cx, cy, cz, cr), (round(sx), round(sy)))
        k.backdrop(self.backdrop, self.floor_y); self.anchors = {}; k.marks = self.anchors
        self._draw(k, s)
        world = k.finish()
        # ---- HUD
        h.clear(); sc = s.scale; hook = self.segs[0]
        if sg["kind"] == "hook" and t >= self.slow_t: h.chip("slowing", "SLOWING...", pal)
        elif sc >= 0.7: h.chip("real", "REAL SPEED", pal)
        else: h.chip("slow", self.slow_label(sg.get("scale", sc)), pal)
        for tx in self.x2_times: h.x2((t - tx) / 1.3, pal)
        if sg["kind"] == "hook" or t < hook["t1"] + 0.25:
            u = ramp(t, 0.42, 0.3) * (1 - ramp(t, hook["t1"] + 0.05, 0.2)); h.title(self.title, self.stat, u, pal)
        if sg["kind"] == "chapter":
            c = self.chapters[sg["index"]]; tin = t - sg["t0"]; left = sg["t1"] - t
            h.caption(c["caption"], 1.0, pal, typed=ramp(tin, 0.06, 0.45))
            if tin < min(2.3, sg["t1"] - sg["t0"] - 0.2): h.badge(sg["index"] + 1, c["name"], ramp(tin, 0.0, 0.22), pal)
            for i, (txt, anchor, off) in enumerate(c["labels"]):
                p = self._anchor(anchor, k)
                if p is None: continue
                u = ramp(tin, 0.5 + 0.32 * i, 0.3) * (1 if left > 0.12 else 0)
                h.label(txt, p[0], p[1], off[0], off[1], u, pal, pal["accent"] if i % 2 == 0 else pal["accent2"])
            if self._strip and c["strip"]: self._hud_strip(h, s, pal, ramp(tin, 0, 0.2))
        elif sg["kind"] == "finale":
            if self.finale: h.caption([self.finale], 1.0, pal, typed=ramp(t - sg["t0"], 0.1, 0.4))
        if sc < 0.34 and sg["kind"] == "chapter":                            # comic pops only when single events are readable
            for tr in self.tracks.values():
                if not tr.pop or tr.rate(t) > 5: continue
                seg_ok = self.chapters[sg["index"]]["bang"]
                for i, age in tr.recent(t, 0.55):
                    if not seg_ok: continue
                    a = tr.at(i) if callable(tr.at) else tr.at; p = self._anchor(a, k)
                    if p is not None: h.bang(tr.pop, p[0], p[1] - 10, age, pal)
        if self.show_gauge: h.gauge(s.rpm, self.gauge_max, pal, self.unit)
        if self.handle: h.handle(self.handle, pal)
        return composite(world, h.a)

    def _anchor(self, a, k):
        """Anchor name or world point -> HUD pixels."""
        if a is None: return None
        if isinstance(a, str):
            p = self.anchors.get(a)
            if p is None: return None
            return p[0] * 1.5, p[1] * 1.5
        q = k.view @ np.array([a[0], a[1], 1.0]); return q[0] * 1.5, q[1] * 1.5

    def _hud_strip(self, h, s, pal, u):
        st = self._strip; n = len(st["cells"]); pos = ((s.rev - st["offset"]) / st["every"]) % 1.0 * n
        h.strip(st["cells"], int(pos) % n, u, pal, st["title"], pulse=max(0.0, 1 - (pos % 1) * 3), colors=st["colors"])

    # ---------------------------------------------------------------- checks and stills
    def check(self):
        self.build(); warn = []; ch = self.chapters
        print(f"{'segment':10s} {'start':>6s} {'end':>6s}  speed          text")
        for sg in self.segs:
            if sg["kind"] == "hook": print(f"{'hook':10s} {sg['t0']:6.2f} {sg['t1']:6.2f}  REAL -> slowing  {' / '.join(self.title)}")
            elif sg["kind"] == "finale": print(f"{'finale':10s} {sg['t0']:6.2f} {sg['t1']:6.2f}  REAL, rev up     {self.finale}")
            else:
                c = ch[sg["index"]]; lab = "REAL SPEED" if sg["scale"] >= 0.7 else self.slow_label(sg["scale"])
                print(f"{'ch ' + str(sg['index'] + 1):10s} {sg['t0']:6.2f} {sg['t1']:6.2f}  {lab:15s} [{c['name']}] {' / '.join(c['caption'])}")
                if sg["t1"] - sg["t0"] < 2.0: warn.append(f"chapter {sg['index'] + 1} is only {sg['t1'] - sg['t0']:.1f} s: too short to read")
        for l in self.title:
            if len(l) > 15: warn.append(f"title line '{l}' is {len(l)} letters: max 15")
        for l in (self.stat or []):
            if len(l) > 31: warn.append(f"stat line '{l}' is {len(l)} letters: max 31")
        for i, c in enumerate(ch):
            if len(c["name"]) > 20: warn.append(f"chapter {i + 1} badge '{c['name']}' is {len(c['name'])} letters: max 20")
            if len(c["caption"]) > 2: warn.append(f"chapter {i + 1} caption has {len(c['caption'])} lines: max 2")
            for l in c["caption"]:
                if len(l) > 31: warn.append(f"chapter {i + 1} caption line '{l}' is {len(l)} letters: max 31")
            for txt, _, _ in c["labels"]:
                if len(txt) > 14: warn.append(f"chapter {i + 1} label '{txt}' is {len(txt)} letters: max 14")
        if not self.timing and self.length in LENGTHS:
            bars = 2 + sum(c["bars"] for c in ch)
            if bars != LENGTHS[self.length]:
                warn.append(f"bars: hook 1 + chapters {bars - 2} + finale 1 = {bars}, but a {self.length} s film is {LENGTHS[self.length]} bars: chapters must add up to {LENGTHS[self.length] - 2}")
        if not self.tracks: warn.append("no events: the film will be silent. Add show.event(...) for what the machine does each cycle")
        for name, tr in self.tracks.items():
            slow_ts = [sg for sg in self.segs if sg.get("scale", 1) < 0.5]
            if slow_ts:
                sg = slow_ts[0]; n = int(((tr.times >= sg["t0"]) & (tr.times < sg["t1"])).sum()); per = n / (sg["t1"] - sg["t0"])
                print(f"event '{name}': {len(tr.times)} in total, {per:.1f} per second in the first slow chapter, sound={tr.sound}")
        if self._draw is None: warn.append("no machine drawing function: decorate one with @show.machine")
        print(f"\nlength {self.dur:.2f} s = {self.nframes} frames   base slow motion 1/{1 / self.s0:.1f}   real speed {self.rpm_real} {self.unit}, idle {self.rpm_idle}")
        print(f"{len(warn)} warning(s)"); [print("  WARNING:", w) for w in warn]
        return len(warn)

    def stills(self, times, sheet="sheet.png", cols=6):
        self.build(); k = Canvas(self.theme); h = Hud(); ims = []
        for t in times:
            ims.append(Image.fromarray(self.frame(int(round(t * FPS)), k, h)).resize((CW // 2, CH // 2), Image.NEAREST))
        cols = min(cols, len(ims)); rows = math.ceil(len(ims) / cols); sh = Image.new("RGB", (cols * CW // 2, rows * CH // 2), (0, 0, 0))
        for i, im in enumerate(ims): sh.paste(im, ((i % cols) * CW // 2, (i // cols) * CH // 2))
        p = self.dir / sheet; sh.save(p); print(f"stills at {', '.join(f'{t:.2f}' for t in times)} s -> {p}"); return p

    def key_times(self):
        """One moment inside every segment plus the big transitions - what to look at before rendering."""
        self.build(); ts = [0.2, 1.4, self.slow_t + 0.5]
        for sg in self.segs[1:-1]: L = sg["t1"] - sg["t0"]; ts += [sg["t0"] + 0.9, sg["t0"] + L * 0.6]
        fin = self.segs[-1]; ts += [fin["t0"] + 0.6, fin["t1"] - 0.3]
        return [round(min(t, self.dur - 0.05), 2) for t in ts]

    # ---------------------------------------------------------------- render
    def _render_range(self, a, b, path):
        k = Canvas(self.theme); h = Hud()
        p = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{CW}x{CH}", "-r", str(FPS), "-i", "-",
                              "-vf", f"scale={OW}:{OH}:flags=neighbor", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p",
                              "-g", "60", str(path)], stdin=subprocess.PIPE)
        for fi in range(a, b): p.stdin.write(self.frame(fi, k, h).tobytes())
        p.stdin.close(); p.wait()
        return str(path)

    def render(self, out="silent.mp4", jobs=0, chunk=5.0, fresh=False):
        self.build(); n = self.nframes; step = int(chunk * FPS)
        import hashlib
        src = Path(sys.argv[0]).resolve(); h = hashlib.sha1(src.read_bytes() if src.exists() else b"")
        h.update(repr((n, self.timing, [c["caption"] for c in self.chapters])).encode()); stamp = h.hexdigest()[:16]
        parts = self.dir / f"parts_{src.stem}"; parts.mkdir(exist_ok=True); mark = parts / "stamp.txt"
        if fresh or not mark.exists() or mark.read_text() != stamp:            # the film changed: finished chunks are stale, start clean
            [f.unlink() for f in parts.glob("*.mp4")]; mark.write_text(stamp)
        todo = [(a, min(n, a + step), parts / f"p{a:06d}.mp4") for a in range(0, n, step)]
        missing = [x for x in todo if not (x[2].exists() and x[2].stat().st_size > 1000)]
        jobs = jobs or max(1, min(os.cpu_count() or 2, 8, len(missing) or 1)); t0 = time.time()
        print(f"rendering {n} frames in {len(todo)} chunks ({len(todo) - len(missing)} already done), {jobs} job(s)"); sys.stdout.flush()
        if missing:
            import multiprocessing as mp
            global _SHOW; _SHOW = self
            if jobs > 1 and "fork" in mp.get_all_start_methods():
                with mp.get_context("fork").Pool(jobs) as pool: pool.starmap(_chunk, [(a, b, str(pth)) for a, b, pth in missing])
            else:
                for m in missing: self._render_range(*m)
        lst = self.dir / "parts.txt"; lst.write_text("".join(f"file '{x[2].resolve()}'\n" for x in todo))
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(self.dir / out)], check=True)
        print(f"picture done in {time.time() - t0:.0f} s -> {out}")

    def audio(self, out="audio.wav"):
        """Synthesize the soundtrack from the same events the picture uses; add the voiceover if there is one."""
        self.build(); mx = synth.Mix(self.dur); ui = synth.Mix(self.dur)
        for tr in self.tracks.values():
            if tr.sound: mx.track(tr.times, tr.sound, tr.gain, tr.pan)
        for d in self._drones: mx.drone(self.clock, d["mult"], d["gain"], d["wave"], pan=d["pan"])
        hook = self.segs[0]
        ui.add(synth.ui_title(), 0.42, 0.9); ui.add(synth.ui_slow(hook["t1"] - self.slow_t), self.slow_t, 1.0)
        for sg in self.segs[1:-1]:
            c = self.chapters[sg["index"]]; ui.add(synth.ui_chapter(), sg["t0"], 0.9)
            for i in range(len(c["labels"])): ui.add(synth.ui_label(), sg["t0"] + 0.5 + 0.32 * i, 0.8)
        for tx in self.x2_times: ui.add(synth.ui_x2(), tx + 0.02, 0.9)
        for tx in self.real_times: ui.add(synth.ui_real(), tx - 0.05, 1.0)
        for tx in self.reslow_times: ui.add(synth.ui_slow(0.35), tx, 0.9)
        ui.add(synth.ui_caption(), self.segs[-1]["t0"] + 0.1, 0.9)
        sfx = mx.stereo(); pk = np.abs(sfx).max() or 1.0; sfx = sfx / pk; u = ui.stereo(); u = u / (np.abs(u).max() or 1.0) * 0.16
        note = "machine events 0 dB, interface blips -16 dB"
        if self.voice:
            v = synth.read_audio(ffmpeg(), self.voice); n = len(sfx); v = np.pad(v, (0, max(0, n - len(v))))[:n]
            env = synth.envelope(v, 0.08); act = env > (env.max() * 0.08 if env.max() > 0 else 1); vr = np.sqrt(np.mean(v[act] ** 2)) if act.any() else 1.0
            v = v * (0.16 / max(vr, 1e-6)); duck = 1.0 - 0.6 * np.clip(synth.envelope(act.astype(float), 0.25) * 1.3, 0, 1)
            bed = (sfx * 0.30 + u * 0.7) * duck[:, None]; st = bed + v[:, None]
            br = 20 * np.log10(np.sqrt(np.mean(bed[act] ** 2)) / 0.16 + 1e-9) if act.any() else -99
            note = f"voice 0 dB (untouched, only level-matched), machine + blips {br:.0f} dB under it while speaking (ducked 8 dB), full level in the gaps"
            pk2 = np.abs(st).max(); st = st / pk2 * 0.89 if pk2 > 0.89 else st
        else:
            st = synth.master(sfx + u)
        synth.write_wav(self.dir / out, st); self.mix_note = note
        f = np.fft.rfftfreq(len(st), 1 / synth.SR); P = np.abs(np.fft.rfft(st.mean(1))) ** 2
        self.low_share = float(P[f < 200].sum() / (P.sum() or 1)); return self.dir / out

    def mux(self, silent="silent.mp4", audio="audio.wav", out="final.mp4", lufs=-14.0):
        ff = ffmpeg(); af, meas = synth.loudnorm_args(ff, self.dir / audio, lufs, -1.0)
        subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(self.dir / silent), "-i", str(self.dir / audio), "-c:v", "copy", "-af", af,
                        "-ar", "44100", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(self.dir / out)], check=True)
        e = subprocess.run([ff, "-hide_banner", "-nostats", "-i", str(self.dir / out), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        import re
        I = re.findall(r"I:\s+(-?[\d.]+) LUFS", e); P = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)
        print(f"sound: {self.mix_note}")
        print(f"loudness {I[-1] if I else '?'} LUFS (target {lufs}), true peak {P[-1] if P else '?'} dBFS, {self.low_share * 100:.0f} % of the energy under 200 Hz")
        return self.dir / out

    def qc(self, video="final.mp4", sheet="qc_sheet.jpg", n=12):
        """Contact sheet cut from the finished file (not from the engine) - proof of what was delivered."""
        ff = ffmpeg(); tmp = self.dir / "qc"; tmp.mkdir(exist_ok=True); ims = []
        for i in range(n):
            t = (i + 0.5) * self.dur / n; p = tmp / f"q{i:02d}.jpg"
            subprocess.run([ff, "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(self.dir / video), "-frames:v", "1", "-vf", "scale=270:480:flags=neighbor", str(p)])
            if p.exists(): ims.append(Image.open(p).convert("RGB"))
        if not ims: return None
        cols = 6; rows = math.ceil(len(ims) / cols); sh = Image.new("RGB", (cols * 270, rows * 480))
        for i, im in enumerate(ims): sh.paste(im, ((i % cols) * 270, (i // cols) * 480))
        sh.save(self.dir / sheet, quality=88); return self.dir / sheet

    def thumb(self, t, out="thumb.png"):
        self.build(); im = Image.fromarray(self.frame(int(round(t * FPS)))).resize((OW, OH), Image.NEAREST); im.save(self.dir / out); return self.dir / out

    # ---------------------------------------------------------------- command line
    def run(self, argv=None):
        argv = list(sys.argv[1:] if argv is None else argv); cmd = argv[0] if argv else "check"
        def opt(kx, d=None):
            return argv[argv.index(kx) + 1] if kx in argv and argv.index(kx) + 1 < len(argv) else d
        if cmd == "check": sys.exit(1 if self.check() else 0)
        elif cmd == "stills":
            ts = [float(x) for x in argv[1].split(",")] if len(argv) > 1 and not argv[1].startswith("-") else self.key_times()
            self.stills(ts)
        elif cmd == "audio": print(self.audio())
        elif cmd == "thumb": print(self.thumb(float(argv[1]) if len(argv) > 1 else 1.0))
        elif cmd == "all":
            if self.check(): print("fix the warnings above first (or they will show in the video)")
            out = opt("--out", "final.mp4"); self.render(jobs=int(opt("--jobs", 0)), fresh="--fresh" in argv)
            self.audio(); self.mux(out=out); q = self.qc(out)
            print(f"DONE -> {self.dir / out}   ({self.dur:.2f} s, {OW}x{OH}, {FPS} fps)   check sheet: {q}")
        else: print("commands: check | stills [t1,t2,...] | audio | thumb <t> | all [--out final.mp4] [--fresh] [--jobs N]")
