#!/usr/bin/env python3
"""Check this machine can render 8-Bit Machines films, offline. Prints what works, what is missing and how long
renders will take. Run once before the first render:  python3 scripts/doctor.py      Created by TechCM."""
import importlib.util, os, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ok = True


def have(mod): return importlib.util.find_spec(mod) is not None


def pip(pkg):
    for extra in ([], ["--user"], ["--break-system-packages"]):
        try:
            if subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--retries", "0", "--timeout", "8", *extra, pkg], capture_output=True, timeout=90).returncode == 0: return True
        except Exception: pass
    return False


print("8-Bit Machines doctor - a skill created by TechCM")
print(f"  python   {sys.version.split()[0]}   cores {os.cpu_count()}")
if sys.version_info < (3, 9): print("  python 3.9 or newer is required"); ok = False
for mod, pkg in (("numpy", "numpy"), ("PIL", "Pillow")):
    if not have(mod):
        print(f"  {mod:8s} missing, trying: pip install {pkg} (needs internet; skipped if offline)")
        pip(pkg); importlib.invalidate_caches()
    good = have(mod); ok &= good
    print(f"  {mod:8s} {'OK' if good else 'MISSING  <- required'}")
ff = shutil.which("ffmpeg")
if not ff:
    if not have("imageio_ffmpeg"): pip("imageio-ffmpeg"); importlib.invalidate_caches()
    if have("imageio_ffmpeg"):
        import imageio_ffmpeg; ff = imageio_ffmpeg.get_ffmpeg_exe()
print(f"  ffmpeg   {'OK ' + ff if ff else 'MISSING  <- required'}"); ok &= bool(ff)
font = HERE.parent / "assets" / "font8.json"
print(f"  font     {'OK' if font.exists() else 'MISSING assets/font8.json  <- required'}"); ok &= font.exists()
if not ok:
    print("\nNOT READY. Rendering needs python3 + numpy + Pillow + ffmpeg + assets/font8.json. Without them: deliver the topic,\n"
          "the chapter plan and (voice films) the script, and say plainly that this environment cannot render the video.")
    sys.exit(1)

sys.argv = [str(HERE.parent / "examples" / "engine_4stroke.py")]
import runpy
mod = runpy.run_path(str(HERE.parent / "examples" / "engine_4stroke.py"), run_name="doctor")
show = mod["show"]; show.dir = Path.cwd(); show.build()
from pixelkit import Canvas
from pixelkit.hud import Hud
from PIL import Image
k, h = Canvas(show.theme), Hud(); t0 = time.time()
for fi in (10, 130, 200, 260, 330, 480): fr = show.frame(fi, k, h)
per = (time.time() - t0) / 6; jobs = max(1, min(os.cpu_count() or 2, 8))
out = Path.cwd() / "doctor_frame.png"; Image.fromarray(fr).save(out)
print(f"  speed    {per * 1000:.0f} ms per frame on one core (test frame: {out}), {jobs} render job(s)")
for name, secs in (("20 s", 20), ("40 s", 40), ("2 min", 120)):
    est = secs * 30 * (per + 0.012) / jobs + 6
    print(f"           {name} film = {secs * 30} frames -> about {max(0.2, est / 60):.1f}-{max(0.4, est * 2.2 / 60):.1f} min")
print("\nREADY. Start a project with:  python3 scripts/new_film.py work   then edit work/film.py and run:  python3 film.py all --out final.mp4")
