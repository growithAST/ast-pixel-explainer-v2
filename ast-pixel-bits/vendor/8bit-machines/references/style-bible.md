# Style bible - what the format is, measured

These numbers come from a frame-by-frame and sample-by-sample study of five reference shorts in this genre (a V-twin, a flat-four, a V8, a rotary and a radial engine; 24-36 s each, 720x1280, 30 fps). The engine reproduces the format; you do not need to tune any of it, but you must not fight it either. Created by TechCM.

## 1. Structure: one continuous shot, on a bar grid

- **No cuts at all.** Scene detection finds zero cuts in all five. The whole film is one shot of one machine; variety comes from camera moves, speed changes and text.
- **Everything sits on a bar grid.** Captions, chapter badges, speed changes and the bangs themselves land on bar lines (3.75 s in the references; this engine uses 3.33 s so that 6 / 12 / 36 bars are exactly 20 / 40 / 120 s).
- **The order never changes:**
  1. **Hook, bar 1:** real speed, machine closed or seen whole, loud. Title card pops in at about 0.45 s ("WHY DOES A ... ?"), one number under it ("AT 5,000 RPM: 83 BANGS A SECOND"). In the last second the chip switches to "SLOWING..." and the sound winds down.
  2. **Slow-motion chapters:** chip shows "SLOW-MO 1/24". Each chapter = one idea: a numbered badge bottom-left for about 2 s, a two-line caption box at the top (line 1 white, line 2 in the accent colour), labels with leader lines, "BANG!" pops on the events.
  3. **Doubling:** from about the middle, each new bar doubles the speed (1/24 -> 1/12 -> 1/6 -> 1/3) with a yellow "X2" top-right. The beat doubles with it.
  4. **Real speed:** badge "REAL SPEED"; the separate bangs have become one tone.
  5. **Finale:** "NOW... FLOOR IT" - rpm sweeps to the red line, camera pulls back to the opening view, so the film loops.

## 2. Picture

- **Two pixel grids.** The machine world is drawn about 180 px wide and scaled up with hard edges (one world pixel = 6 video pixels). The HUD text is finer (one HUD pixel = 4 video pixels) in an 8x8 pixel font. This two-grid mix is most of the "8-bit" look.
- **Flat colours + halftone light.** No smooth gradients anywhere: shadows, vignette and glows are ordered-dither patterns between a few steps.
- **Cutaway.** The machine is shown sliced open. Cut faces are cream; moving metal grey; rods copper; fresh charge blue dots; combustion orange/yellow squares with a dithered glow; exhaust grey squares.
- **Background:** a dark wall (brick / panel / grid) and a floor line, a stand under the machine, halftone vignette. Dark navy, brown-garage or olive-hangar palettes. The machine is the brightest thing on screen.
- **HUD, fixed places:** speed chip top-left; title / caption top-centre; X2 top-right; cycle strip and chapter badge bottom-left; round gauge bottom-right. Nothing else.

## 3. Camera ("how they zoom")

Measured by tracking the frames:
- **Holds creep.** Inside a chapter the camera pushes in about 1 % per second. It is never frozen.
- **Moves happen on bar lines** and take 0.4-0.6 s with an eased, slightly overshooting curve: a turn to a new view, a punch-in of 1.5-2.5x onto the part being explained, a pull-back. One move per chapter, two at most.
- **Follow the action:** in one reference the camera punches in 2.4x on a cylinder and then hops to the next firing cylinder on every beat.
- **Shake = bang.** Every combustion kicks the camera 3-8 px (of 720) for about 0.1 s. At real speed this becomes a constant fine tremble.
- **Finale:** pull back to the opening framing.

In the engine: `cam=dict(x, y, zoom, rot)` per chapter, `cam2=(fraction, dict(...))` for a second move, `show.cam.key(show.when(chapter, frac), ...)` for hops. Creep and shake are automatic.

## 4. Animation ("how they animate")

- **It is a simulation, not keyframes.** Parts move by real kinematics from one crank angle; valves, gas, flashes, the gauge and the cycle strip are all functions of that same angle. That is why slow motion and real speed look right without any extra work.
- **Speed changes are changes of time scale**, not of drawing. The first slow speed is chosen so the main event lands on the beat (2 or 4 per bar); every X2 doubles it.
- **Text animates in three ways only:** pop-in with a small overshoot (title, badge), typewriter (captions, about 0.45 s), blink-out (BANG!, X2).
- **Flashes decay in real time** (about 0.1 s), so at real speed they merge into a steady glow.

## 5. Sound ("what kind of sound")

Measured on the five references:
- **No voice and no music.** The soundtrack is the machine, synthesized: one short sound per physical event.
- **Bass-heavy.** 85-96 % of the energy is below 200 Hz; the strongest band is 40-90 Hz. A bang is a pitched sub thump (sweeping down to about 43 Hz) with a short burst of noise and a click on top.
- **Slow motion = single thumps on the beat;** real speed = the same thumps so close together that they become a tone at the firing rate (83 per second sounds as an 83 Hz growl; a rotary's 300 per second as a 300 Hz buzz).
- **Small chip-style blips** mark the title, each chapter, each label and each X2, about 16-20 dB under the bangs. A falling sweep covers "SLOWING...".
- **Almost mono.** Only V engines pan left bank / right bank (about +-6 dB).
- **Levels:** slow-motion bars sit about 5 dB under the real-speed bars; the finale is the loudest.

## 6. Sync and normalization

- **Sync:** sound onsets match the picture's flash frames within one frame (33 ms) in the references. Here both come from the same event list, so the error is under 1 ms.
- **Loudness:** all five references measure **-14.1 LUFS** integrated, peaks between -0.4 and -5 dBFS. The engine does a two-pass EBU R128 normalization to **-14 LUFS, true peak under -1 dB**, and prints the result.
- **With a voiceover:** the voice is level-matched only (never cut, stretched or filtered); machine sounds drop about 8 dB while the voice speaks and return to full level in the gaps.

## 7. Pre-render checklist (look at `sheet.png`)

1. Hook frame: machine fills 50-70 % of the width, title readable, hook number under it, chip says REAL SPEED.
2. Every chapter: the part named in the caption is the biggest thing in frame; caption is two lines and inside the frame; badge visible at chapter start.
3. Labels: boxes inside the frame, leader lines end on the right part, no label covers the action.
4. The cutaway reads: you can tell what is metal, what is gas, what is burning.
5. BANG! (or your pop word) appears on the part where the event happens.
6. Gauge shows a believable number in every frame.
7. Real-speed and finale frames: the casing is back, glow is steady, nothing is cropped.
8. Nothing important sits under the HUD rows (top 90 px and bottom 90 px of the 480-px HUD grid).
