#!/usr/bin/env python3
"""Start a film project from a worked example:  python3 new_film.py <folder> [--from engine|motor]
Creates <folder>/film.py already pointing at this skill's engine.      Created by TechCM."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
a = sys.argv[1:]
if not a or a[0].startswith("-"): sys.exit("usage: new_film.py <folder> [--from engine|motor]")
src = {"engine": "engine_4stroke.py", "motor": "dc_motor.py"}[a[a.index("--from") + 1] if "--from" in a else "engine"]
dst = Path(a[0]); dst.mkdir(parents=True, exist_ok=True); out = dst / "film.py"
if out.exists(): sys.exit(f"{out} already exists - edit it, or choose another folder")
code = (HERE.parent / "examples" / src).read_text(encoding="utf-8")
old = 'sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))'
if old not in code: sys.exit("example layout changed: cannot find the engine path line")
out.write_text(code.replace(old, f"sys.path.insert(0, {str(HERE)!r})"), encoding="utf-8")
print(f"created {out} from examples/{src}\nnext: edit the Show, events, chapters and draw() for your machine, then\n  cd {dst} && python3 film.py check && python3 film.py stills && python3 film.py all --out final.mp4")
