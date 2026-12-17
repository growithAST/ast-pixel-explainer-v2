# TechCM Creative - 8-Bit Machines (a skill for Gemini)

**Created by TechCM.**

Makes vertical "how it works" engineering shorts in the 8-bit pixel look, entirely from code: a machine cut open, real speed -> slow motion -> X2 -> real speed, pixel captions, BANG! pops, and a soundtrack synthesized from the machine's own events. 1080x1920, 30 fps, -14 LUFS.

## Download

### [⬇️ Download ZIP (8bit-machines.zip)](https://github.com/krishnagoswami52/8bit-machines/raw/main/8bit-machines.zip)

Click the link above and `8bit-machines.zip` saves straight to your computer, ready to upload.

> Used the green **Code → Download ZIP** button instead? That works too, with one extra step: unzip the file you got (`8bit-machines-main.zip`) once, and inside the folder you will find `8bit-machines.zip`. Upload that one. Do not upload `8bit-machines-main.zip` itself, because Gemini will not find `SKILL.md` inside the extra folder.

## Install

1. In Gemini open **Skills -> Create -> Upload**.
2. Choose `8bit-machines.zip` (do not unzip it; `SKILL.md` must stay at the top level of the zip).
3. Save. The skill is named `8bit-machines`.

## Use

In a chat type `@8bit-machines` (or `/8bit-machines`) and send. It will:

1. give **5 new topics** (or take your own),
2. ask **sound only or voiceover**,
3. ask the length: **20 seconds, 40 seconds or 2 minutes**,
4. sound only: build and render the video straight away,
5. voiceover: write the script, wait for your voice file (your own voice is best; ElevenLabs or any text-to-speech app also works), then render,
6. deliver the MP4 with titles, a caption and a cover frame.

## What it needs

A chat mode where Gemini can run code with Python 3, numpy, Pillow and ffmpeg (Neon recommended; Hydrogen also works). The skill checks this first (`scripts/doctor.py`) and says plainly if something is missing. No internet is used while rendering.

## What is inside

- `8bit-machines.zip` - the ready-to-upload skill (everything below, zipped)
- `SKILL.md` - the pipeline Gemini follows
- `scripts/pixelkit/` - the engine: canvas, HUD, clock, sound, parts, film
- `examples/` - three worked films (a 4-stroke engine, a V-twin, a DC motor)
- `references/` - topic finder, film recipe, engine reference, the measured style bible
- `assets/font8.json` - the pixel font, packed as text

Created by TechCM. Licence: `LICENSE.txt`. Credits: `references/credits.md`.
