---
name: ast-pixel-bits
description: Pixel "how it works" Shorts by Grow With AST (9:16, 1080x1920, 60 fps, free and local). Asks 5 questions one by one - Loop or Start to End, Sound or Voiceover, Topic (5 "How..." ideas), Smooth Video or 8-bit Video, default or own music. Smooth = full three.js 3D with cutaways, moving cameras, cel shading and pixel-block flows. 8-bit = a 3D pixel intro -> flat 2D 8-bit cutaway (8-Bit Machines by TechCM, bundled) -> 3D outro. Default music and sound effects are made in code, so they are free to monetize and never claimed. Storyboard of real frames, then render after the user's OK with the skill's own renderer. Use for "ast-pixel-bits", "pixel bits", "8-bit machines video", "smooth pixel video", "how it works pixel short", "loop pixel short".
---

# AST Pixel Bits (by Grow With AST)

Two styles, picked in Question 4:
- **Smooth** = full 3D. The explanation happens inside the 3D world: cutaways, moving cameras, cel shading, pixel-block flows. The sections of this file below "Design before coding".
- **8-bit** = a 3D pixel intro melts into a flat 2D 8-bit cutaway with slow-motion chapters, then melts back into 3D. Follow `references/legacy.md` and skip the Smooth sections here.

Always, in both styles:
- The place (background + environment) matches the topic: a station hall for an escalator, a helipad for a helicopter, a kitchen for a mixer. Never a default road or workshop for a topic that does not belong there.
- 9:16, 1080x1920, 60 fps, free and local. No paid tools, no cloud, no AI image or video generation: everything is drawn in code.
- Flow: questions → (script) → build → **storyboard of real frames** → the user's OK → render with `scripts/render.py`. No other review step.

## Where it runs (tell the user at the start if their setup can't render)
| Where | What works |
|---|---|
| Laptop/desktop: Claude Code, Gemini CLI, Antigravity, Codex (Mac, Windows, Linux) | everything: build, storyboard, render |
| Gemini (phone or laptop) + Google Colab: open `colab/ast_pixel_bits.ipynb` | everything (Colab installs the browser and ffmpeg itself) |
| Claude app or Gemini app chat on a phone (free plans too) | the questions, topic, script, shot plan and storyboard plan in words. The final render needs a laptop or Colab: say so plainly, then give the user the exact Colab steps |

First time on a computer: `python3 scripts/doctor.py --fix` (installs numpy, Pillow, playwright + its Chromium). It must print READY; ffmpeg is the only thing the user installs by hand (it says how).

## The start questions: ONE per message, in this order (both styles)

Ask one question, wait for the answer, then ask the next. Write "Question N of 5", number the choices and put the default in brackets. Skip a question the user already answered (for example when they give the topic or a script). Talk in the user's language. When revising a film, reuse the answers already given.

**Question 1 of 5: Loop or Start to End?**
> 1. **Loop** - the video ends on exactly the frame it starts with, so it plays forever without a visible restart.
> 2. **Start to End** [default] - it starts at one point and ends at another (the machine drives or moves out of frame).

**Question 2 of 5: Sound only or Voiceover?**
> 1. **Sound only** [default] - music + machine sounds, no voice.
> 2. **Voiceover** - I write the script, you record it in your own voice, the film is timed to it.

**Question 3 of 5: Topic.** Give exactly 5 fresh topics, **one line each, every one starting with "How"**, a machine or mechanism with a moving inside part. Example:
> 1. How do car engine pistons work?
> 2. How does a jet engine push a plane?
> 3. How does a bicycle gear change work?
> 4. How does a washing machine spin dry clothes?
> 5. How does a lock open with a key?
> (or type your own)

**Question 4 of 5: Smooth Video or 8-bit Video?**
> 1. **Smooth Video** [default] - full 3D all the way: the camera flies from the outside straight into the working parts (`v2/` piston example).
> 2. **8-bit Video** - 3D pixel intro → flat 2D 8-bit cutaway with slow-motion chapters → 3D outro (`references/legacy.md`).
> 3. **Both** - one film in each style on the same topic, to compare (`examples/escalator/` shows one shared 3D rig for both).

**Question 5 of 5: Music?**
> 1. **Default music** [default] - made in code for this film, at its own tempo, in a mood that fits the topic. Free to use and monetize; YouTube will never claim it.
> 2. **My own music** - send the file (MP3 / WAV / M4A). The whole film is put on its beat. Only use music you have the rights to.
- Own song: `python3 scripts/beats.py SONG` measures its BPM and picks 3 song points on beats (loud hook, quiet part for the slow chapters, loud again for real speed). Build the film at that BPM; never speed the song up or slow it down. With a voiceover, refuse a song with vocals (ask for another).

Then:
- **Voiceover:** write the script (below), paste every spoken line in the chat, ask for the recording (MP3/WAV/M4A), then build and time the shots to it.
- **Sound only:** start building at once. A script the user pasted becomes the on-screen captions (short, one line per shot).
- Work in a fresh folder per version (`my_film/v1`, `v2`, ...). Never overwrite a version the user already approved.

## Voiceover script (when chosen)
- 20-40 s spoken, short lines, the user's own language and way of talking.
- Line 1 = the question, said over the hook ("Escalator ki steps jaati kahan hain?"). Then one or two lines per part or chapter: what the viewer sees, why it happens. Last line = the payoff over the ending, plus one short follow/subscribe ask if they want it.
- Each line must match the picture at that moment. No filler ("so guys", "in this video"), no facts you are not sure of.

## Default music: mood by topic
`scripts/music.py` writes chiptune/synth music at the film's BPM, in sections that follow the film (groove under the hook, calm under the slow-motion part, groove back for real speed, a final hit). `python3 scripts/music.py --list` shows the moods.
| Topic | mood | good BPM |
|---|---|---|
| everyday machines, locks, clocks, escalators | `curious` | 100-115 |
| engines, cars, bikes, racing | `drive` | 125-150 |
| flight, planes, helicopters, rockets | `uplift` | 95-115 |
| water, plants, weather, gentle topics | `calm` | 85-100 |
| electricity, circuits, phones, AC | `tech` | 115-130 |
| anything, classic arcade feel | `retro` | 110-140 |
Change `music_seed` in `film.json` (1, 2, 3...) for a different tune in the same mood, so films don't all sound the same. Sound effects come from `scripts/sfx.py` (boom, whoosh, swirl, metal hit, slams, riser, thunder, engine rev, pass-by, clicks...), also made in code.

## Design before coding (Smooth)
- Build a specific visual question, reveal the working mechanism, show cause and effect from more than one angle and return to the result. Time each shot for readability and sound. 30-60 s when needed.
- Original geometry only, all in code. Match the setting to the subject. Plan foreground detail, midground landmarks and distant atmosphere. A circuit, an aerial landscape and a workshop need different worlds.
- Rig real joints. Drive linked parts and sound events from one clock. Reveal internals through selective panels, cutaway shells or a short x-ray. Keep the working motion visible in perspective. Use a dedicated 3D inspection scene for dense parts.
- Use a low tracking view, a motivated push toward the mechanism, an orbit and a close-up where each helps. Never cover the subject with UI. Short outlined captions, one amber emphasis, projected labels and temporary measurements. No default title boxes or permanent gauges.
- Start at 360x640 or 270x480 with nearest upscaling to 1080x1920. Four light bands, directional shadows, rim light and selective dark edges. Check silhouettes, moving joints, clearances, readable labels and full-frame composition.

## Smooth camera transitions (default)
Moving from a vehicle into a 3D inspection scene: keep one moving rig, one absolute clock and one continuous camera curve. Compute eye and target in part-local coordinates and transform both through the mounted part's scale, rotation and translation. Match field of view and aspect. Blend the environments over the moving, aligned part with eased ends. Never reset pose, zoom, lighting or phase at the cut. Fade the old caption before the new one, then fade in the tracking labels.
- The car example uses `v2/assets/handoff.js`: shared camera over beats 11-24, environment blend 13.6-18.6, ignition at 16. Adapt transform, timing and lens to each new rig.
- Check landmark positions through the overlap and at both ends: no double edges, single-frame jumps, labels popping in or motion stalling.

## Pixel impact and sound (every Smooth film)
- Show the material entering, moving through and leaving the mechanism as readable moving pixel blocks, in the real direction through the real ports. Combustion: cyan intake, compressed blue, white ignition core, gold/orange fragments, fading exhaust. Other topics: water droplets, chips, air puffs. Never imply combustion where there is none.
- Every big release of energy gets a short local burst and a synced sound: list `[beat, kind, gain]` in `film.json` `impacts` (kinds `blast`, `in`, `out`); `scripts/impact_mix.py` layers them on the music. Drive particles from the rig's own phase (`v2/assets/flow.js`). If you retime, change both phase and cue times.

## Build (Smooth)
`K` = this skill's folder. `F` = the new film folder.
1. Copy `v2` to a working source folder for the new topic. Keep `index.html` and `kit.js`. Replace `car.js`, `track.js`, `engine.js` and `scene.js` as needed; remove unused models. Set `film.json` `bpm`, `beats`, `width`, the ordered `[startBeat, shotName]` shots, `mood`, and `slow` = `[first, last]` beat of the slow part (the music goes calm there). Every pose comes from absolute time (seeking backwards must work). Loops: camera, motion phases, scenery and sound must match at the seam.
2. Make the film folder (music is made automatically unless `--audio` is given):
```sh
python3 "$K/scripts/new_3d.py" "$F" --source "$SOURCE" --mode line --mood curious --name "How escalators work"
#   own song (already cut to the film):  --audio song_cut.m4a        voice-over:  --voice my_voice.m4a --voice-at 0.3
python3 "$K/scripts/storyboard.py" "$F"
```
3. Look at `F/storyboard/storyboard.jpg` yourself first: fix errors, clipping, blank frames, jumps. Then **send it to the user and stop for their OK.** Fix notes in the film's own `assets/` and make a new storyboard.
4. After the OK: `python3 "$K/scripts/render.py" "$F" --out "$F/final.mp4"` (60 fps, about 10x the film length on a laptop). It checks itself at the end; give the user the MP4.

## Build (8-bit)
See `references/legacy.md` (the 2D film with the bundled 8-Bit Machines, `new_film.py`, `make_cues.py`, storyboard, render).

## Files
| Path | What |
|---|---|
| `v2/` | Smooth example (car engine pistons) |
| `template/` | 8-bit film template (3D host + 2D clip + sound script) |
| `examples/escalator/` | one topic in both styles: shared 3D rig, station world, the 2D `film.py` |
| `scripts/render.py` | the renderer: the film's page in a headless browser, frame by frame, into an H.264/AAC MP4 (also `--stills` for storyboards) |
| `scripts/music.py`, `sfx.py`, `mix.py`, `beats.py` | music + sound effects made in code, the mixer (-14 LUFS), the beat finder for own songs |
| `scripts/new_3d.py`, `new_film.py`, `storyboard.py`, `impact_mix.py`, `loop_audio.py`, `doctor.py` | builders, storyboard, sound helpers, setup check |
| `vendor/8bit-machines/` | 8-Bit Machines by TechCM, bundled unchanged under its licence |
| `colab/ast_pixel_bits.ipynb` | run everything in Google Colab (Gemini, phone or laptop) |

Credits and licences: `NOTICE.md`.
