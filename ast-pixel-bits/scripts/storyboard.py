#!/usr/bin/env python3
"""Storyboard of REAL frames (always shown before any render): one frame per story beat, from the film's own timing.
  python3 storyboard.py FILM_DIR   ->  FILM_DIR/storyboard/storyboard.jpg (+ the single frames)
Frames come from scripts/render.py (the same engine as the final video). Loop films also get a seam check (last frame vs first frame)."""
import json, os, subprocess, sys
from pathlib import Path
film = Path(sys.argv[1]).resolve(); F = json.load(open(film / "film.json"))
if "shots" in F:
    shots = [(name,(b + (F["shots"][i+1][0] if i+1<len(F["shots"]) else F["beats"]))*30/F["bpm"]) for i,(b,name) in enumerate(F["shots"])]
    if F["mode"]=="loop": shots.append(("Seam",F["DUR"]-1/60))
else:
    E = json.load(open(film / "sound" / "events.json"))
    B = 60 / F["bpm"]; b = lambda n: n * B; off = F["clip_start"] - F["clip_media_start"]
    chs = [s for s in E["segs"] if s["kind"] == "chapter"]
    shots = [("Hook: title", 1.6), ("Body turns x-ray", b(7.0)), ("Dive inside", b(11.0)),
             ("Merge 3D -> 2D", b(F["J1"]))]
    shots += [(f"2D chapter {i + 1}", (s["t0"] + s["t1"]) / 2 + off) for i, s in enumerate(chs)]
    shots += [("Merge 2D -> 3D", b(F["J2"]) - 0.1), ("Pull out, solid", b(F["J2"] + 6.5))]
    shots += [("Loop: = frame 1", F["DUR"] - 1 / 60)] if F["mode"] == "loop" else [("Outro", b(F["J2"] + 10.3)), ("End frame", F["DUR"] - 0.4)]
out = film / "storyboard"; out.mkdir(exist_ok=True)
ats = ",".join(f"{t:.3f}" for _, t in shots) + (",0" if F["mode"] == "loop" else "")
subprocess.run([sys.executable, str(Path(__file__).with_name("render.py")), str(film), "--stills", ats, "--outdir", str(out)], check=True)
from PIL import Image, ImageDraw, ImageFont
frames = sorted(out.glob("frame-*.png"))
font = ImageFont.truetype(str(film / "assets" / "fonts" / "PressStart2P-Regular.ttf"), 11)
tw, th, cols = 270, 480, 6; rows = -(-len(shots) // cols)
sheet = Image.new("RGB", (cols * (tw + 16) + 16, rows * (th + 56) + 16), "#101225"); d = ImageDraw.Draw(sheet)
for i, ((name, t), f) in enumerate(zip(shots, frames)):
    x, y = 16 + (i % cols) * (tw + 16), 16 + (i // cols) * (th + 56)
    sheet.paste(Image.open(f).convert("RGB").resize((tw, th), Image.NEAREST), (x, y + 40))
    d.text((x, y), f"{i + 1}. {t:.1f}s", font=font, fill="#ffd23c"); d.text((x, y + 20), name[:23], font=font, fill="#f4f4ff")
sheet.save(out / "storyboard.jpg", quality=90); print(out / "storyboard.jpg")
if F["mode"] == "loop":
    import numpy as np
    L = lambda p: np.asarray(Image.open(p).convert("RGB"), float)
    last, first = L(frames[len(shots) - 1]), L(frames[-1])
    print(f"loop seam: last frame vs first frame = {np.abs(last - first).mean():.2f} (a normal frame step is ~2-3; above 6 = a visible jump)")
