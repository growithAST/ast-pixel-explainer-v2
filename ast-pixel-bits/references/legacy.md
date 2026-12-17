# ast-pixel-bits: the 8-bit style

One film = **3D intro → 2D 8-bit chapters → 3D outro**, joined so softly they don't feel like cuts:
- The 3D world and the object's body fade to the 2D navy until only the inside part is left.
- That part sits at the 2D part's size and place on screen.
- A Bayer pixel dissolve runs for 1.5 beats while the 2D cover is still opening.

Example: `examples/escalator/` (`film.py` = the 2D film, `station_world.js` + `escalator.js` = the topic's 3D world and object).

**Fixed, never asked:** the pixel look (`references/look_tests_opening.png`, look #2), slow merges, 60 fps, the beat grid from the music, the title card + stat strip in the 3D hook (the 2D film's own title is switched off).

The start questions are in SKILL.md. This file is used when the answer to Question 4 is **8-bit Video** (or Both).
- **Voiceover:** write the script (SKILL.md "Voiceover script"): line 1 over the 3D hook, one or two lines per 2D chapter, the last line on the outro. Paste the lines, ask for the recording, then build.
- **Sound only:** start building at once.
- **Either way:** storyboard first (step 6), render only after the user's OK.

Length: the 2D part is a 20 s 8-Bit Machines film (4 chapters), so the whole film is about 28-36 s. Change it only if the user asks.

## Build (laptop or Colab: see SKILL.md "Where it runs")

`K` = this skill's folder. The 2D engine, **8-Bit Machines by TechCM**, is bundled unchanged in `$K/vendor/8bit-machines` (its own guide: `vendor/8bit-machines/SKILL.md` and `references/film-recipe.md`). Never edit its files.

1. **Check the computer:** `python3 $K/scripts/doctor.py` → READY.

2. **The 2D film** in `my_film/twod/`:
   - Write `film.py` with the 8-Bit Machines recipe. Start from `$K/examples/escalator/film.py`, keeping its **top block**:
     - it finds the bundled kit in the usual skill folders (`~/.claude/skills`, `~/.gemini/skills`, `~/.agents/skills`, `~/.codex/skills`); anywhere else, run it with `PIXELKIT=$K/vendor/8bit-machines`;
     - `BPM` = the film's tempo (default music: pick one from the mood table; own song: the BPM `beats.py` measured);
     - `_pf.BAR = 8 * BEAT` puts the chapters on the music's bar grid;
     - `Hud.title` is switched off, so the title lives in the 3D hook.
     These change two values at run time from our file; the kit's files stay untouched.
   - Run `python3 film.py check`, then `python3 film.py all --out final.mp4` (this also writes `silent.mp4`, the clip we use).
   - Copy `$K/twod/dump_events.py` next to it and run it: it writes `events.json`, the film's own clock.
   - Voiceover: the kit's `align.py` times the chapters to the voice first (its SKILL.md, Stage 5).

3. **The film folder** (every timing number comes from the 2D clock):
   ```bash
   python3 $K/scripts/new_film.py my_film/v1 --mode line --twod my_film/twod \
     --title "WHERE DO|ESCALATOR STEPS|GO?" --stat "MORE THAN HALF|ARE HIDDEN" \
     --label "ESCALATOR" --bpm 107.7 --mood curious --soft-hits
   ```
   - `--mode loop|line`. The middle title line is yellow. `--hits` = the 2D event tracks that get hit sounds (default: all but ticks/clicks).
   - Sound options: `--mood` (default music feel), `--vehicle` (engine rev + pass-by), `--soft-hits` (light clunks instead of slams), `--song FILE --song-points a,b,c` (own music), `--voice FILE --voice-at 0.3` (voice-over).
   - Re-run with `--refit` after the 2D film changes (the sound choices are kept). Never edit the timing numbers by hand.

4. **The 3D host** (`my_film/v1/assets/scene.js`). The template object is a car on a sunset road with a 4-cylinder engine group `eng`.
   - **The world always matches the topic.** The sunset road is only for cars and road vehicles.
     - Any other topic: hide the road world (`world.children.forEach(c => c.visible = false)`) and build a group for the right place in the object's own frame: a station hall for an escalator, a helipad for a helicopter, a kitchen for a mixer, a lab for a circuit. Floor, walls, props and lights; the sky can stay if the place is open.
     - Add it to `scene` as its own group so `fadeWorld` fades it to navy at the joins. Hide any `GridHelper` once it is dark (its lines don't fade).
     - The 2D film follows the same place: pick the nearest `backdrop` (`brick | panel | grid | plain`) and draw the place's details first in `draw()` (lights, pillars, signs, props), away from the zoomed chapter frames and the captions.
     - Example: `examples/escalator/station_world.js` + the top of its `film.py`'s `draw`.
   - **Engine topics:** keep the car as it is.
   - **Anything else:** replace the car body and the `eng` group with the new object and its inside part (toon materials, boxes, lathes and lofts, all in code). Keep every timeline function (`xrayAt`, `darkAt`, `showAt`, `rpsAt`, `CAM`). Then **match the inside part to the 2D**:
     1. Take a still of the 3D at J1 − 1 beat (`render.py --stills <s>`) and the 2D's first chapter frame (`ffmpeg -ss <t_in> -i silent.mp4 -frames:v 1 f.png`).
     2. Put them side by side with a grid.
     3. Set `engAt()`'s height and fov factor until both are the same width and height on screen.
   - The pose at the join must match the 2D frame. `REV_JOIN` = the rev the 2D hook ends on; it changes with the BPM, so read it again after any tempo change.

5. **Sound** (all made in code unless the user gave a song):
   ```bash
   cd my_film/v1 && python3 sound/make_cues.py
   ```
   It makes the music (or cuts the user's song at its `song_points`), places every sound effect on the film's own events, ducks the music under hits and voice, mixes to −14 LUFS and writes `assets/audio/soundtrack.m4a`. Loop films: the music runs 2 s past the end and its tail rings out over the start, so the loop is seamless.

6. **Storyboard of real frames (always, before any render):**
   - `python3 $K/scripts/storyboard.py my_film/v1` → send `my_film/v1/storyboard/storyboard.jpg`.
     - One frame per beat: hook, x-ray, dive, merge, every 2D chapter, merge back, pull out, then the ending (or the loop frame).
     - Loop films also print the **seam check**: last frame vs first frame must be about a normal frame step (2-3). Above 6 is a visible jump: fix it first.
   - **Stop and wait for the user's OK.**

7. **Render after the OK, always 60 fps:**
   - `python3 $K/scripts/render.py my_film/v1 --out my_film/final.mp4`. It checks the result itself (H.264 + AAC, 1080x1920, 60 fps).
   - Loop films: also make `ffmpeg -stream_loop 2 -i final.mp4 -c copy loop3.mp4` and watch the seam.

## How loop mode works (`window.MODE = "loop"` in `timeline.js`)
- The camera's last key is `CAM[0]` (the opening shot). No exit, no flash, no FLOOR IT card.
- The machine comes back to its opening speed; the road / scenery moves a whole number of repeating tiles; wheels turn a whole number of times; wobbles repeat a whole number of times.
- The rendered video stops one frame before `DUR`; the frame at `DUR` equals frame 0, so the seam is one normal frame step.

## Look switches (off by default)
`scene.js` has tested switches: `LOOK.mode: 4` + `palette` (the 2D's flat colours × 4 light steps), `LOOK.flatEngine`, `LOOK.edges: false`, `LOOK.dusk`. Use them only if the user asks for a flatter look. Test sheet: `references/3D_vs_2D_flat_engine.jpg`.

## Files
| Path | What |
|---|---|
| `template/` | the film: `index.html`, `assets/scene.js` (3D + look + merges + loop), `assets/timeline.js`, kit (three.js r170, postprocessing, GSAP, Press Start 2P), `sound/make_cues.py` |
| `scripts/new_film.py` | template → film folder, all timing from the 2D clock; `--refit` |
| `scripts/storyboard.py` | real-frame storyboard + loop seam check |
| `scripts/render.py` | the final 60 fps MP4 |
| `scripts/loop_audio.py` | folds the soundtrack's tail into its head (loop mode) |
| `twod/dump_events.py` | the 2D film's clock → `events.json` |
| `vendor/8bit-machines/` | 8-Bit Machines by TechCM, unchanged |
