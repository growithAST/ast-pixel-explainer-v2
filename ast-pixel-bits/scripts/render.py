#!/usr/bin/env python3
"""ast-pixel-bits renderer: plays a film folder (index.html) frame by frame in headless Chromium and writes the MP4.
This is the skill's own engine: no other video tool or review app is needed.

  python3 render.py FILM_DIR                       -> FILM_DIR/out/film_60fps.mp4 (H.264 + AAC, 1080x1920, 60 fps)
  python3 render.py FILM_DIR --fps 30 --out x.mp4  (a quick draft)
  python3 render.py FILM_DIR --stills 1.6,4.2,9   -> FILM_DIR/storyboard/frame-01.png ... (used by storyboard.py)

Needs: Python 3.9+, `pip install playwright` + `python -m playwright install chromium` (or Google Chrome installed), ffmpeg.
How a frame is made (every frame is a pure function of time t):
  .clip elements are shown only between data-start and data-start + data-duration,
  <video class="clip"> is seeked to t - data-start + data-media-start,
  window.__timelines.main (GSAP) is seeked to t, then the page gets an "hf-seek" event with {time: t}.
"""
import os, argparse, functools, http.server, json, shutil, subprocess, sys, threading
from pathlib import Path

SEEK_JS = r"""
async (t) => {
  for (const el of document.querySelectorAll('.clip')) {
    const s = parseFloat(el.dataset.start || 0), d = parseFloat(el.dataset.duration || 1e9);
    const on = t >= s && t < s + d;
    el.style.visibility = on ? 'visible' : 'hidden';
    if (el.tagName === 'VIDEO' && on) {
      const want = Math.max(0, t - s + parseFloat(el.dataset.mediaStart || 0));
      const fps = parseFloat(el.dataset.fps || 30), f = Math.floor(want * fps + 1e-3);
      if (el._pbFrame !== f && Math.abs(el.currentTime - (f + 0.5) / fps) > 1e-4) {                       // a 30 fps clip in a 60 fps film: every other frame needs no seek
        el._pbFrame = f;
        await new Promise(r => {
          let done = false; const fin = () => { if (!done) { done = true; r(); } };
          el.addEventListener('seeked', () => {      // seeked = decoded; then give the compositor up to 150 ms to show it
            if (el.requestVideoFrameCallback) { el.requestVideoFrameCallback(() => fin()); setTimeout(fin, 150); } else fin();
          }, { once: true });
          setTimeout(fin, 3000); el.currentTime = (f + 0.5) / fps;   // aim at the middle of the source frame
        });
      }
    }
  }
  const tl = window.__timelines && window.__timelines.main; if (tl) tl.seek(t, false);
  window.dispatchEvent(new CustomEvent('hf-seek', { detail: { time: t } }));
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
}
"""
READY_JS = r"""
async () => {
  const b = (window.__hf && window.__hf.buildReady) || {};
  await Promise.all(Object.values(b));
  await document.fonts.ready;
  for (const v of document.querySelectorAll('video')) {
    v.muted = true; v.pause();
    if (v.readyState < 2) await new Promise(r => { v.addEventListener('loadeddata', r, { once: true }); v.load(); });
  }
  document.querySelectorAll('audio').forEach(a => { a.muted = true; a.pause(); });
  return true;
}
"""


def serve(folder):
    """ES modules do not load from file://, so the film is served on a free local port."""
    class Quiet(http.server.SimpleHTTPRequestHandler):
        """Quiet, and with byte ranges: the browser can only seek inside a <video> when the server answers Range requests."""
        def log_message(self, *a): pass

        def send_head(self):
            rng = self.headers.get("Range")
            path = Path(self.translate_path(self.path))
            if not rng or not path.is_file():
                return super().send_head()
            size = path.stat().st_size
            a_, _, b_ = rng.replace("bytes=", "").partition("-")
            start = int(a_) if a_ else max(0, size - int(b_))
            end = min(int(b_), size - 1) if (a_ and b_) else size - 1
            f = open(path, "rb"); f.seek(start)
            self.send_response(206)
            self.send_header("Content-Type", self.guess_type(str(path)))
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Length", str(end - start + 1))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            self._left = end - start + 1
            return f

        def copyfile(self, src, dst):
            left = getattr(self, "_left", None)
            if left is None:
                return super().copyfile(src, dst)
            while left > 0:
                chunk = src.read(min(65536, left))
                if not chunk: break
                dst.write(chunk); left -= len(chunk)
            self._left = None
    h = functools.partial(Quiet, directory=str(folder))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    srv.handle_error = lambda *a: None          # the browser drops range requests it no longer needs: not an error
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/index.html"


def launch(p):
    args = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required"]
    if os.environ.get("PB_BROWSER") == "chrome":          # force the installed Google Chrome
        return p.chromium.launch(channel="chrome", args=args)
    try:
        return p.chromium.launch(args=args)
    except Exception as e1:            # no Playwright Chromium downloaded: use the installed Google Chrome
        try:
            return p.chromium.launch(channel="chrome", args=args)
        except Exception:
            sys.exit(f"No browser for rendering. Run:  python -m playwright install chromium\n({e1})")


def film_info(folder):
    html = (folder / "index.html").read_text(encoding="utf-8")
    import re
    dur = float(re.search(r'id="root"[^>]*data-duration="([\d.]+)"', html).group(1))
    m = re.search(r'<audio[^>]*src="([^"]+)"', html)
    return dur, (folder / m.group(1)) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film", type=Path)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--stills", help="comma-separated seconds: save PNG frames instead of a video")
    ap.add_argument("--outdir", type=Path)
    a = ap.parse_args()
    folder = a.film.resolve()
    if not shutil.which("ffmpeg") and not a.stills:
        sys.exit("ffmpeg is needed for the MP4 (Colab / Linux: apt install ffmpeg, Mac: brew install ffmpeg)")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("Run:  pip install playwright  &&  python -m playwright install chromium")
    dur, audio = film_info(folder)
    srv, url = serve(folder)
    with sync_playwright() as p:
        br = launch(p)
        page = br.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(url, wait_until="load")
        page.wait_for_function("window.__hf && window.__hf.buildReady", timeout=60000)
        page.evaluate(READY_JS)
        if errs:
            sys.exit("page error: " + errs[0])
        if a.stills:
            out = a.outdir or folder / "storyboard"; out.mkdir(parents=True, exist_ok=True)
            for f in out.glob("frame-*.png"): f.unlink()
            for i, t in enumerate(float(x) for x in a.stills.split(",")):
                page.evaluate(SEEK_JS, min(t, dur - 1e-3))
                page.screenshot(path=str(out / f"frame-{i + 1:02d}.png"))
            print(f"{i + 1} frames -> {out}")
        else:
            out = a.out or folder / "out" / f"film_{a.fps}fps.mp4"; out.parent.mkdir(parents=True, exist_ok=True)
            n = int(round(dur * a.fps))
            cmd = ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(a.fps), "-c:v", "png", "-i", "-"]
            if audio and audio.exists():
                cmd += ["-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k", "-t", f"{n / a.fps:.4f}"]
            cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "medium", "-r", str(a.fps), "-movflags", "+faststart", str(out)]
            ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            for i in range(n):
                page.evaluate(SEEK_JS, i / a.fps)
                ff.stdin.write(page.screenshot(type="png"))
                if i % (a.fps * 2) == 0:
                    print(f"\r{i / a.fps:6.1f} / {dur:.1f} s", end="", flush=True)
            ff.stdin.close(); ff.wait()
            print(f"\rdone -> {out}  ({n} frames, {a.fps} fps)")
            if errs:
                print("page errors while rendering:", errs[:3])
        br.close()
    srv.shutdown()


if __name__ == "__main__":
    main()
