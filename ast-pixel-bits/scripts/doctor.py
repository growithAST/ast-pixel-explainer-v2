#!/usr/bin/env python3
"""ast-pixel-bits: check this computer can render (Mac, Windows, Linux, Colab). Prints READY or what to install.
  python3 doctor.py [--fix]      (--fix runs the pip + browser installs for you)"""
import importlib.util, shutil, subprocess, sys
from pathlib import Path

K = Path(__file__).resolve().parent.parent
FIX = "--fix" in sys.argv
ok = True


def say(good, msg, how=""):
    global ok
    print(("OK       " if good else "MISSING  ") + msg + ("" if good or not how else f"   ->  {how}"))
    ok &= good


def has(mod): return importlib.util.find_spec(mod) is not None


if FIX:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numpy", "pillow", "playwright"])
    subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"])

say(sys.version_info >= (3, 9), f"Python {sys.version.split()[0]}", "Python 3.9 or newer")
say(has("numpy") and has("PIL"), "numpy + Pillow", "pip install numpy pillow")
vpx = shutil.which("ffmpeg") and "libvpx-vp9" in subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
say(shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None, "ffmpeg + ffprobe",
    "Mac: brew install ffmpeg | Windows: winget install ffmpeg | Linux/Colab: apt install ffmpeg")
say(bool(vpx), "ffmpeg has the VP9 encoder (libvpx)", "install a full ffmpeg build (brew / winget / apt ffmpeg all have it)")
say(has("playwright"), "playwright (drives the browser that draws the frames)", "pip install playwright")
if has("playwright"):
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            try: b = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
            except Exception: b = p.chromium.launch(channel="chrome")
            pg = b.new_page(); gl = pg.evaluate("!!document.createElement('canvas').getContext('webgl2')")
            vp9 = pg.evaluate("""document.createElement('video').canPlayType('video/webm; codecs="vp9"')"""); ver = b.version; b.close()
        say(gl, f"browser {ver} with WebGL2", "python3 -m playwright install chromium")
        say(bool(vp9), "browser plays VP9 video (the 8-bit 2D clip)", "python3 -m playwright install chromium")
    except Exception as e:
        say(False, "browser", f"python3 -m playwright install chromium  ({str(e).splitlines()[0][:80]})")
say((K / "vendor" / "8bit-machines" / "scripts" / "pixelkit").is_dir(), "8-Bit Machines by TechCM (bundled, for the 8-bit style)",
    "re-download this skill: vendor/8bit-machines is missing")
print("READY" if ok else "NOT READY (run: python3 scripts/doctor.py --fix, and install ffmpeg)")
sys.exit(0 if ok else 1)
