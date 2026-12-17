# AST Pixel Bits

Make 9:16 pixel "how it works" Shorts (60 fps) with an AI agent: a 3D pixel object, the camera dives inside, the
working parts move, all drawn in code. Two styles: **Smooth** (full 3D) and **8-bit** (3D → 2D 8-bit cutaway → 3D).
Music and sound effects are made in code too, so they are free to monetize.

**Start:** give your agent this folder and say *"use the ast-pixel-bits skill"*. It asks 5 questions one by one,
shows you a storyboard of real frames, and renders only after your OK. Instructions for the agent: [ast-pixel-bits/SKILL.md](ast-pixel-bits/SKILL.md).

| Where | How |
|---|---|
| Claude Code, Gemini CLI, Antigravity, Codex (Mac / Windows / Linux) | put the folder in your skills folder (e.g. `~/.claude/skills/ast-pixel-bits`), run `python3 scripts/doctor.py --fix` once, install ffmpeg if it says so |
| Gemini on phone or laptop | open `ast-pixel-bits/colab/ast_pixel_bits.ipynb` in Google Colab and run the cells |
| Claude / Gemini chat app on a phone | plans the film with you (questions, script, storyboard plan); the render needs a laptop or Colab |

Credits: [ast-pixel-bits/NOTICE.md](ast-pixel-bits/NOTICE.md). 2D engine: 8-Bit Machines by TechCM (bundled unchanged).
