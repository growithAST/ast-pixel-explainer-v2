# Engine reference - pixelkit

`from pixelkit import *` gives `Show`, `P` (parts), `timing`, easing helpers and `THEMES`. Needs Python 3.9+, numpy, Pillow and ffmpeg; nothing else, no internet. Created by TechCM.

## Commands (run inside the project folder)

| Command | Does |
|---|---|
| `python3 film.py check` | prints the segment table, speed labels, events per second; must end with `0 warning(s)` |
| `python3 film.py stills` | frames from every segment -> `sheet.png` (or `stills 4.2,7.9` for exact seconds) |
| `python3 film.py all --out final.mp4` | renders, synthesizes sound, normalizes, muxes, writes `qc_sheet.jpg`; re-run to resume; `--fresh` starts over; `--jobs N` |
| `python3 film.py audio` | only the soundtrack -> `audio.wav` |
| `python3 film.py thumb 7.5` | a 1080x1920 cover frame -> `thumb.png` |
| `python3 SKILL/scripts/align.py voice.mp3 script.txt --out timing.json` | sentence timings of a voiceover |

## Show(...)

```python
show = Show(
    title=["WHY DOES A", "V8", "RUMBLE?"],   # 2-3 lines, max 15 letters each; with 3 lines the middle one is the accent
    stat=["AT IDLE:", "55 BANGS A SECOND"],  # 1-2 lines under the title, max 31 letters; last line accent
    theme="navy",          # navy | garage | hangar | lab | steel
    backdrop="brick",      # brick | panel | grid | plain
    floor_y=104,           # world y of the floor line
    length=20,             # 20 | 40 | 120 (sound-only films; checked against the chapters' bars)
    rpm_real=6000, rpm_idle=1200, rpm_max=7500,
    per_rev=0.5,           # main events per revolution
    beats_per_bar=2,       # main events per bar in the first slow chapter (2 or 4)
    unit="RPM",            # gauge unit (max 4 letters), e.g. "RPM", "HZ"
    hook_cam=dict(x=0, y=12, zoom=1.7, rot=0),
    finale="NOW... FLOOR IT",   # finale caption, or None
    handle=None,           # "@channel" only if the user asks
    voice=None, timing=None,    # voice films: path of the audio, and Timing.load("timing.json")
)
```
`show.show_gauge = False` hides the gauge for machines without a meaningful speed.

### show.event(name, every, offset, sound, gain, pan, pop, at, shake)
Something that happens once every `every` revolutions, first at `offset` revolutions (0 = the main event; the engine lines it up with the first frame of chapter 1). `sound`: one of the voices below or `None`. `gain` 0-1. `pan` -1 left ... +1 right. `pop`: comic word shown on each event in slow motion ("BANG!", "FLIP!", "CLICK!"), drawn at `at` = a mark name, a world point, or `lambda i: name`. `shake`: camera kick (1 = bang, 0 = none).

### show.drone(mult, gain, wave)
A continuous tone at `mult` x revolutions per second, `wave` = saw | square | sine. It is silent below about 18 Hz, so it vanishes in slow motion and returns at real speed: use it for motors, turbines, pumps, anything that whines.

### show.strip(cells, every, offset, title)
The cycle strip above the badge: names of the steps of one cycle of `every` revolutions (2-5 short cells); the current one lights up. Firing orders work too: `show.strip(["1", "3", "4", "2"], every=2)`.

### show.chapter(name, caption, bars=1, speed=None, cam=None, cam2=None, labels=None, say=None, bang=True, strip=True)
- `name` badge text; `caption` 1-2 lines.
- `bars` length in bars (sound-only). `say` first sentence index (voice films).
- `speed` None = automatic climb; a number = multiple of the base slow motion (1, 2, 4, 8); `"real"`.
- `cam=dict(x, y, zoom, rot)` in world units / degrees; move starts on the bar line. `cam2=(0.5, dict(zoom=3, dur=0.4))` adds a second move at that fraction of the chapter.
- `labels=[("TEXT", "mark.name" or (wx, wy), (dx, dy)), ...]` max 14 letters; `(dx, dy)` = offset of the box from the anchor in HUD pixels (the HUD is 270 x 480; positive dx = right, positive dy = down). They appear one by one from 0.5 s.
- `bang=False` hides pops in that chapter; `strip=False` hides the strip.

`show.when(chapter_number, frac)` -> video time, for extra `show.cam.key(t, x=, y=, zoom=, rot=, dur=, ease="io"|"back"|"out")` moves (call `show.build()` first).

## The drawing function

```python
@show.machine
def draw(k, s): ...
```
**State `s`:** `s.rev` revolutions turned, `s.ang` = rev x 360, `s.t` video seconds, `s.scale` time scale, `s.slow` (True in slow motion), `s.rpm`, `s.kind` hook | chapter | finale, `s.chapter` index, `s.u` progress 0-1 inside the segment, `s.cut` 0 closed -> 1 cutaway open, `s.cyc(period, offset)` position 0-1 in a cycle, `s.flash("event", decay)` 1 -> 0 after each event, `s.since("event")`, `s.count("event")`, `s.rate("event")`, `s.show.tracks["event"].recent(s.t, window)` -> [(index, age), ...].

**Canvas `k`** (world units; colours = role names from the theme or "#rrggbb"):
| Call | Draws |
|---|---|
| `with k.at(x, y, ang=0, s=1):` | move / rotate (degrees, clockwise) / scale everything inside; nest freely |
| `k.poly(pts, fill, line)` `k.rect(x, y, w, h, fill, line)` `k.box(cx, cy, w, h, fill, line, ang)` | shapes |
| `k.circle(cx, cy, r, fill, line, a0=, a1=)` `k.ring(cx, cy, r_out, r_in, fill, line, a0, a1)` | discs, pie slices, rings, arc bands |
| `k.thick(x0, y0, x1, y1, w, fill, line)` `k.line(pts, col, lw)` `k.dashed(...)` `k.dot(x, y, col, size)` | bars, lines, pixels |
| `k.gas(x, y, w, h, n, col, seed, jitter, size, col2)` | n dots milling inside a rectangle |
| `k.burst(x, y, age, n, speed, col, seed, ang, spread, life, gravity, size)` | particles thrown `age` seconds ago |
| `k.stream(pts, n, phase, col, size)` | dots travelling along a path (phase 0-1) |
| `k.flame(x, y, ang, length, power)` | flickering jet |
| `k.glow(x, y, r, col, power)` | dithered additive light |
| `k.shadow(x, y, rx, ry, depth)` `k.light(x, y, r, amount)` | halftone shadow / pool of light |
| `k.cover(pts, fill, s.cut, line)` | casing that dissolves as the cutaway opens |
| `k.mark(name, x, y)` | anchor for labels and pops |
| `k.world(x, y)` `k.screen(x, y)` | where a local point is |

Theme roles: `bg bg2 line floor floor2 metal metal2 metal3 metal4 block block2 cream cream2 accent accent2 hot ink fuel fuel2 fire fire2 ember smoke copper red green water white`.

## Parts (`P.`) - all draw around their own origin

**Kinematics:** `P.slider(theta_deg, r, rod)` piston-pin distance; `P.bump(c, a, b)` eased 0-1 window; `P.stroke_of(cycle)` -> ("power" | "exhaust" | "intake" | "compression", progress); `P.gear_mesh(ang1, teeth1, teeth2, line_deg)`; `P.cam_lift(ang, toward, lift)`.

**Piston engines:** `P.crank(k, theta_deg, r, web)` -> pin; `P.cylinder(k, theta_deg, cycle, bore, stroke, rod, flash, name, ...)` complete cutaway cylinder with valves, plug, charge, flash; marks `<name>.plug .chamber .crown .pin .wrist .intake .exhaust .top`; `P.wankel(k, shaft_deg, R, e, flash, name)`.

**Rotating:** `P.gear(k, r, teeth, ang, fill, cx, cy)`, `P.wheel(k, r, ang, spokes)`, `P.fan(k, r, blades, ang)`, `P.bearing(k, r_out, r_in, balls, ang)`, `P.cam(k, base, lift, ang)`, `P.belt(k, x1, y1, r1, x2, y2, r2, phase)`.

**Structure and fluids:** `P.pipe(k, pts, w, fill, glow=0..1)`, `P.spring(k, x0, y0, x1, y1, coils, w)`, `P.ram(k, length, bore, ext)`, `P.tank(k, x, y, w, h, level, liquid)`, `P.stand(k, w, y, plate)`, `P.arrow(k, x0, y0, x1, y1)`, `P.bolts(k, pts)`.

**Electric:** `P.magnet(k, x, y, w, h, "N"|"S")`, `P.arc_magnet(k, r_out, r_in, a0, a1, pole)`, `P.coil(k, x, y, w, h, turns, on)`, `P.armature(k, r, poles, ang, lit)`, `P.commutator(k, r, segs, ang)`, `P.brush(k, x, y, w, h, spark, side)`, `P.battery(k, x, y, w, h, name)`, `P.wire(k, pts, flow)`, `P.field(k, x0, x1, y, rows, h, phase)`.

Anything else: compose it from primitives the same way the parts do (read `scripts/pixelkit/parts.py`; each part is 5-25 lines).

## Sound voices (for `show.event(sound=...)`)

| Voice | Use it for |
|---|---|
| `bang` | combustion, explosion, hammer blow: sub thump + noise + click |
| `thud` | softer low hit: a piston reversing, a pole passing, a heavy part landing |
| `clunk` | mid knock: lever, clutch, latch, solenoid |
| `tick` | small metal click: valve, tooth, ratchet, relay |
| `puff` | a breath of gas: exhaust, intake, air valve |
| `whoosh` | something sweeping past: blade, rotor tip, intake rush |
| `hiss` | steam, spray, compressed air |
| `zap` | spark, arcing contact, coil switching |
| `glug` | liquid stroke or bubble |
| `ping` | clear ring: struck part, sensor trigger |

Voices shorten and get quieter as events crowd together, so slow motion gives separate hits and real speed gives a tone at the event rate. Interface blips (title, chapters, labels, X2, slowing, real) are added automatically about 16 dB under the machine. The mix is mastered and normalized to -14 LUFS (true peak under -1 dB); with a voiceover the machine ducks 8 dB under speech.

## Voice films

```python
VOICE = "voice.mp3"
T = timing.Timing.load("timing.json")            # from align.py
show = Show(..., voice=VOICE, timing=T)
show.chapter("FOUR STROKES", [...], say=1)        # sentence 0 is the hook
```
Segment lengths come from the sentences; `bars` and `length` are ignored; the film is the voice plus a 2.4 s finale.

## Limits to know

- 2D cutaways with pan / zoom / rotate; there is no 3D orbit. Show depth by layering (far parts first).
- Text is ASCII capitals. Caption lines 31 letters, title lines 15, badge 20, labels 14.
- Frames must be pure functions of `s`: no `random`, no state kept between frames (use `rnd(seed, i)`).
