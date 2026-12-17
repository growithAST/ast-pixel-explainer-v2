# Film recipe - from a topic to `film.py`

Follow these steps for every film. The three examples (`examples/engine_4stroke.py`, `examples/v_twin.py`, `examples/dc_motor.py`) are this recipe carried out. Created by TechCM.

## Step 1 - Find the machine's cycle and its events

Write down, before any code:
- **One cycle** = how many revolutions? (4-stroke cylinder: 2. Brushed 3-coil motor: 1/6 between flips. Gear pair: 1 / teeth.)
- **The main event** in that cycle and how often it happens per revolution -> `per_rev`. (Single 4-stroke: 0.5. V8: 4. 3-coil DC motor: 6.)
- **The other events** inside the cycle, with their position in revolutions (exhaust opens at 0.5, intake at 1.0 ...). Each gets a quieter sound. A cycle with 3-4 different sounds is heard as a beat; one sound alone is thin.
- **Three speeds:** `rpm_real` (the hook, impressive but true), `rpm_idle` (the speed being explained), `rpm_max` (finale red line).
- **The hook number** = rpm_real / 60 x per_rev, rounded honestly.

## Step 2 - Choose the first slow speed

`beats_per_bar` = how many main events fall in one bar (3.33 s) in the first slow chapter. The engine derives "SLOW-MO 1/N" from it.
- A cycle the viewer must follow step by step (four strokes, one commutation): **2** (one cycle about 1.7 s).
- Simple repeating hits (firing order across many cylinders, gear teeth): **4**.
The check command prints events per second in the first slow chapter: aim for 0.6-1.3.

## Step 3 - Lay out the chapters

Sound-only films are counted in bars (1 bar = 3.33 s). Hook and finale take 1 bar each and are added automatically.

| Length | Chapter bars to fill | A good layout |
|---|---|---|
| 20 s | 4 | 4 chapters x 1 bar: parts -> first half of the cycle -> second half (X2) -> REAL SPEED |
| 40 s | 10 | 6-8 chapters: parts (1) -> each step of the cycle (1-2 each) -> the "why" (2) -> a consequence or comparison (1-2) -> REAL SPEED (1) |
| 2 min | 34 | 3 acts of about 10 bars, each act its own slow -> X2 -> real climb: Act 1 how it works, Act 2 why it sounds / feels / fails that way, Act 3 the variation (bigger, faster, modern version); then a 4-bar REAL SPEED recap |

- Leave `speed=None` for the automatic climb (first 60 % of chapters at base slow motion, then doubling, last chapter real). For acts in a 2-minute film set speeds yourself: `speed=1, 1, 2, 4, "real"` then start the next act at `speed=1` again.
- Each chapter: a **badge** of 2-3 words (max 20 letters), a **caption** of two lines (max 31 letters each; line 2 is the punch line in the accent colour), **one camera position** that makes the named part the biggest thing in frame, and **0-3 labels**.
- The last chapter is always real speed and says what the separate events have become ("THAT IS THE RUMBLE").
- Caption style: short, physical verbs, numbers. "BOTH RODS SHARE / ONE CRANKPIN". "SHORT GAP, LONG GAP: / THAT IS POTATO-POTATO". No full stops at line ends, no filler.

## Step 4 - Draw the machine

Inside `@show.machine def draw(k, s):`
1. Work in world units: the frame is 180 wide x 320 tall at zoom 1, origin at the centre, y down, floor at `FLOOR` (about 104). Build the machine roughly 80-110 units tall around (0, 20); the hook camera zooms about 1.7.
2. Start with `P.stand(k, width, FLOOR)`; draw far things first (pipes, flywheel), then the section, then anything in front.
3. **Drive everything from `s.rev` / `s.ang`.** A second cylinder is the same part with a phase offset; a meshing gear uses `P.gear_mesh`; a follower uses `P.cam_lift`; a piston uses `P.slider`. If a part's motion has no formula in `parts.py`, write the formula from its geometry (it is always sin / cos of `s.ang` plus a constraint).
4. Show state with the colour code: `k.gas` for charge and smoke, `k.glow` + `s.flash("event")` for flashes, `k.stream` for flow and current, `k.burst` for puffs and sparks after an event (`s.show.tracks["name"].recent(s.t, life)`), `k.flame` for jets.
5. `k.mark("name", x, y)` every point a label or a pop should attach to.
6. Give the machine an outside: `k.cover(outline, "block", s.cut, "ink")` over the section, plus a few details drawn only `if s.cut < 0.5`. The hook then opens as a cutaway and the finale closes again.
7. Finish with `k.light(...)` flashing the wall on the main event.

Machines not in the examples follow the same pattern:
- **V / boxer / radial / inline engines:** one `P.crank` (or one per throw) and N x `P.cylinder` inside `k.at(0, 0, bank_angle)` with `theta = s.ang - bank_angle` and `cycle = (s.rev - firing_offset_i) % 2`; one `show.event` per cylinder (pan left bank -0.5, right bank +0.5).
- **Gear trains / gearboxes:** `P.gear` + `P.gear_mesh`; event = one tooth of the slowest gear (`tick`), engagement = `clunk`.
- **Pumps / hydraulics:** `P.ram`, `P.tank`, `P.pipe` + `k.stream`; event = each stroke (`glug`), valves `tick`.
- **Turbos / jets / fans:** `P.fan` wheels on a shaft, `k.stream` for gas paths, `show.drone` for the whine, event = a marked blade passing (`whoosh`).
- **Rotary:** `P.wankel`; three bangs per rotor turn = one per shaft turn.
- **Electric:** `P.armature`, `P.arc_magnet`, `P.coil`, `P.commutator`, `P.brush`, `P.wire`, `P.field`; event = each switch of current (`zap` / `tick`), plus `show.drone`.

## Step 5 - Check, look, render

`python3 film.py check` -> `0 warning(s)`; `python3 film.py stills` -> open `sheet.png`, compare with the checklist in `style-bible.md`; `python3 film.py all --out final.mp4`.

## Voiceover script (voice films only)

- **Sentence 1 = the hook**, spoken over the real-speed opening: the question plus the number. ("Ek chhota sa engine har second pachaas dhamake kaise jhel leta hai?")
- **Then one or two sentences per chapter**, each saying what the picture shows at that moment, in order. Physical, concrete, no "in this video".
- **The last sentence belongs to the REAL SPEED chapter** and names what the events have become.
- No outro line: the film ends with 2.4 s of rev-up after the voice, so it loops.
- Lengths: 20 s film -> 5-6 sentences, about 50 words Hinglish / Hindi or 60 English. 40 s -> 9-11 sentences, about 100 / 120 words. 2 min -> 24-30 sentences, about 300 / 360 words.
- One sentence per line in `script.txt`. Numbers written as spoken. No stage directions in the text.
- In `film.py`: `say=i` on each chapter = the index of its first sentence (0 is the hook). A chapter runs until the next chapter's sentence starts, so chapters can own several sentences.
- On-screen captions stay short English capitals even when the voice is Hinglish or Hindi: they are labels, not subtitles.
