#!/usr/bin/env python3
"""ast-pixel-bits: make (or re-fit) a film folder from the template around a finished 2D 8-bit clip.

  python3 new_film.py DEST --mode loop|line --twod WORK_DIR \
      --title "HOW DO CAR|ENGINE PISTONS|WORK?" --stat "AT 6,000 RPM:|200 BANGS A SECOND" \
      --label "4-CYLINDER ENGINE" --hits c1,c2,c3,c4 [--bpm 136] [--mood drive] [--vehicle] [--soft-hits]
      [--song my_song.mp3 --song-points 12.5,40.2,71.0] [--refit]

WORK_DIR = the 2D film's folder: silent.mp4 (from `film.py all`) + events.json (from twod/dump_events.py).
Copies template/ to DEST (or, with --refit, only rewrites the timing / text of an existing DEST), copies the clip to
assets/engine2d.mp4 and events.json to sound/, and writes every timing number from the 2D film's own clock:
  CLIP_BEATS = first chapter start (end of the 2D hook) -> last chapter end (REAL SPEED), in beats
  the 2D clip comes in 0.75 beat before J1 (the slow pixel merge) and is cut where the outro takes over.
Loop mode drops the FLOOR IT card. Then run sound/make_cues.py (music + sound effects + mix, all made in code).
"""
import argparse, json, re, shutil, subprocess
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("dest"); ap.add_argument("--mode", choices=["loop", "line"], required=True)
ap.add_argument("--twod", required=True); ap.add_argument("--title", required=True); ap.add_argument("--stat", default="")
ap.add_argument("--label", default="INSIDE"); ap.add_argument("--hits", default="")
ap.add_argument("--bpm", type=float, default=136.0)
ap.add_argument("--mood", default="", help="default music feel: curious, drive, uplift, calm, tech, retro (python3 music.py --list)")
ap.add_argument("--vehicle", action="store_true", help="cars, bikes, trains: engine rev + pass-by sounds")
ap.add_argument("--soft-hits", action="store_true", help="light machines (escalator steps, clocks): soft clunks, not slams")
ap.add_argument("--song", default="", help="the viewer's own song (else music is made in code)")
ap.add_argument("--song-points", default="", help="hook,slow,real in song seconds (python3 beats.py SONG)")
ap.add_argument("--voice", default="", help="the viewer's recorded voice-over (music ducks under it)")
ap.add_argument("--voice-at", type=float, default=0.3, help="seconds into the film where the voice starts")
ap.add_argument("--refit", action="store_true")
a = ap.parse_args()
dest, twod = Path(a.dest).resolve(), Path(a.twod).resolve()
E = json.load(open(twod / "events.json"))
if not a.refit:
    if dest.exists() and any(dest.iterdir()): raise SystemExit(f"{dest} is not empty (use --refit to update it)")
    shutil.copytree(SKILL / "template", dest, dirs_exist_ok=True)
shutil.copy(twod / "silent.mp4", dest / "assets" / "engine2d.mp4")
# VP9 copy: the browser that renders (Playwright's Chromium, e.g. in Colab / Linux) may not play H.264; VP9 plays everywhere.
# Short keyframe interval so every seek lands fast. Without libvpx in ffmpeg the page keeps the MP4.
webm = dest / "assets" / "engine2d.webm"
vp9 = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(twod / "silent.mp4"), "-an", "-c:v", "libvpx-vp9", "-crf", "18", "-b:v", "0",
                      "-g", "15", "-row-mt", "1", "-deadline", "good", "-cpu-used", "4", "-pix_fmt", "yuv420p", str(webm)]).returncode == 0
if not vp9 and webm.exists(): webm.unlink()
shutil.copy(twod / "events.json", dest / "sound" / "events.json")

BEAT = 60 / a.bpm
if abs(E["beat"] - BEAT) > 1e-6: print(f"WARNING: the 2D film's beat is {E['beat']:.4f} s, the bed's {BEAT:.4f} s: patch BAR in film.py")
chs = [s for s in E["segs"] if s["kind"] == "chapter"]
t_in, t_out = chs[0]["t0"], chs[-1]["t1"]
CLIP_BEATS = round((t_out - t_in) / BEAT, 4)
J1, OUT = 16, 16
J2 = J1 + CLIP_BEATS; DURB = J2 + OUT; DUR = DURB * BEAT
clip_start, clip_media = (J1 - 0.75) * BEAT, t_in - 0.75 * BEAT
clip_dur = (CLIP_BEATS + 0.75) * BEAT
hits = [h for h in a.hits.split(",") if h] or [k for k in E["events"] if not re.search(r"tick|valve|click", k)]

# timeline.js: the "fit" lines
tl = (dest / "assets" / "timeline.js").read_text()
for key, val in (("BEAT", f"60 / {a.bpm:g}"), ("MODE", json.dumps(a.mode)), ("CLIP_BEATS", f"{CLIP_BEATS:g}"), ("PART_LABEL", json.dumps(a.label.upper()))):
    tl, n = re.subn(rf"^window\.{key} = [^;]*;", f"window.{key} = {val};", tl, flags=re.M); assert n == 1, key
(dest / "assets" / "timeline.js").write_text(tl)

# index.html: durations, the 2D clip, the cards
h = (dest / "index.html").read_text()
f4 = lambda x: f"{x:.4f}"
def attr(el_id, name, val):
    global h
    h, n = re.subn(rf'(id="{el_id}"[^>]*?{name}=")[^"]*(")', rf"\g<1>{val}\g<2>", h); assert n == 1, (el_id, name)
for el in ("root", "gl", "ui", "music"): attr(el, "data-duration", f4(DUR))
h = re.sub(r'(id="v2d"[^>]*?src=")[^"]*(")', r"\g<1>assets/engine2d." + ("webm" if vp9 else "mp4") + r"\g<2>", h)
attr("v2d", "data-start", f4(clip_start)); attr("v2d", "data-duration", f4(clip_dur)); attr("v2d", "data-media-start", f4(clip_media))
h = re.sub(r"END = [0-9.]+;", f"END = {f4(DUR)};", h)
lines = [x.strip().upper() for x in a.title.split("|")]
card = "<br>".join(f'<span class="y">{x}</span>' if i == 1 else x for i, x in enumerate(lines))
h = re.sub(r'(id="t_hook"[^>]*><div class="card"[^>]*>).*?(</div></div>)', rf"\g<1>{card}\g<2>", h)
if a.stat:
    sl = [x.strip().upper() for x in a.stat.split("|")]
    strip = "<br>".join(f'<span class="y">{x}</span>' if i == 1 else x for i, x in enumerate(sl))
    h = re.sub(r'(id="s_hook"[^>]*><div class="strip">).*?(</div></div>)', rf"\g<1>{strip}\g<2>", h)
else:
    h = re.sub(r'\s*<div id="s_hook".*?</div></div>', "", h)
if a.mode == "loop":
    h = re.sub(r"\s*<!-- LINE-ONLY -->.*?\n", "\n", h)
elif 'id="t_floor"' in h:
    attr("t_floor", "data-start", f4((J2 + 9.5) * BEAT))
(dest / "index.html").write_text(h)

# film.json (read by sound/make_cues.py and scripts/render.py)
old = json.load(open(dest / "film.json")) if (dest / "film.json").exists() else {}
keep = {k: old[k] for k in ("song", "song_points", "mood", "vehicle", "soft_hits", "music_seed", "voice", "voice_at") if k in old}   # sound choices survive --refit
if a.song: keep["song"] = str(Path(a.song).resolve())
if a.song_points: keep["song_points"] = [float(x) for x in a.song_points.split(",")]
if a.mood: keep["mood"] = a.mood
if a.vehicle: keep["vehicle"] = True
if a.soft_hits: keep["soft_hits"] = True
if a.voice: keep["voice"] = str(Path(a.voice).resolve()); keep["voice_at"] = a.voice_at
if keep.get("song") and len(keep.get("song_points", [])) != 3: raise SystemExit("--song needs --song-points hook,slow,real (python3 scripts/beats.py SONG)")
json.dump(dict(**keep, skill=str(SKILL), fps=60, mode=a.mode, bpm=a.bpm, J1=J1, J2=J2, DUR_BEATS=DURB, DUR=round(DUR, 4), clip_start=round(clip_start, 4),
               clip_media_start=round(clip_media, 4), hits=hits, title=lines), open(dest / "film.json", "w"), indent=1)
clip_len = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(dest / "assets" / "engine2d.mp4")],
                                capture_output=True, text=True).stdout or 0)
if clip_len and clip_media + clip_dur > clip_len + 0.05: print(f"WARNING: the 2D clip is {clip_len:.2f} s, the film needs it to {clip_media + clip_dur:.2f} s")
print(f"{dest.name}: {a.mode}, {DUR:.3f} s ({DURB:g} beats), joins at {J1 * BEAT:.3f} s and {J2 * BEAT:.3f} s, 2D {t_in:.3f}-{t_out:.3f} s, hits {hits}")
