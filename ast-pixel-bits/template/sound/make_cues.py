"""ast-pixel-bits cue sheet for the 8-bit style: 3D intro + 2D clip + 3D outro, then the mix.
  python3 sound/make_cues.py            (run inside the film folder; writes sound/cues.json and assets/audio/soundtrack.m4a)

Reads film.json (scripts/new_film.py) and sound/events.json (the 2D film's own clock, twod/dump_events.py).
Music:
  - default: made in code at the film's BPM (scripts/music.py), in the film's own sections:
    groove under the hook, calm under the slow-motion 2D chapters, groove again at real speed. film.json "mood" picks the feel.
  - own song: film.json "song" (a file) + "song_points" [hook, 2D slow part, real speed] in song seconds (scripts/beats.py
    measures them; the film must be built at the song's BPM).
Sound effects: made in code (scripts/sfx.py), so everything is free to use and monetize.
Voice-over: film.json "voice" (file) + "voice_at" (s): added on top, the music ducks under it.
Loop mode: the last bed runs TAIL s past the end and scripts/loop_audio.py folds that tail into the head."""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).parent; FILM = HERE.parent
F = json.load(open(FILM / "film.json"))
E = json.load(open(HERE / "events.json"))
K = Path(F["skill"]); sys.path.insert(0, str(K / "scripts"))
import sfx as SFX, music as MUSIC

BEAT = 60 / F["bpm"]; b = lambda n: n * BEAT
LOOP = F["mode"] == "loop"; TAIL = 2.0 if LOOP else 0.0
J1, J2, DUR = b(F["J1"]), b(F["J2"]), b(F["DUR_BEATS"])
OFF = F["clip_start"] - F["clip_media_start"]   # 2D clip time -> film time
chs = [s for s in E["segs"] if s["kind"] == "chapter"]
x2 = (E["x2"] or [chs[len(chs) // 2]["t0"]])[0] + OFF
real = (E["real"] or [chs[-1]["t0"]])[0] + OFF
slow0 = b(11.5)

S = SFX.make(HERE / "sfx"); fx = lambda n: str(S / f"{n}.wav")
if F.get("song"):                                              # the viewer's own song
    SONG = F["song"]; SRC_INTRO, SRC_2D, SRC_REAL = F["song_points"]
else:                                                          # default: our own music, made for this film
    rb = round(real / BEAT * 4) / 4
    tail_b = (DUR + TAIL) / BEAT - rb
    layout = [("groove", F["J1"]), ("calm", rb - F["J1"])] + ([("groove", tail_b)] if LOOP else [("groove", tail_b - 4), ("end", 4)])
    info = MUSIC.make(HERE / "music.wav", F["bpm"], F.get("mood", "retro"), layout, F.get("music_seed", 1))
    SONG = info["file"]; SRC_INTRO, SRC_2D, SRC_REAL = 0.0, J1 - 0.1, real   # the song already follows the film's clock

music = [
  dict(src=SONG, **{"from": 0.0, "to": J1 + 0.1}, src_start=SRC_INTRO, fade_out=0.1, tapestop=[slow0, J1],
       auto=[[0, {"db": 0, "lp": 20000}], [slow0, {"lp": 20000}], [J1, {"lp": 500, "db": -6}]]),
  dict(src=SONG, **{"from": J1 - 0.1, "to": real + 0.02}, src_start=SRC_2D, fade_in=0.3, fade_out=0.02,
       auto=[[J1, {"lp": 600, "db": -6}], [x2, {"lp": 2500, "db": -4}], [real - 1.2, {"lp": 12000, "db": -3}], [real, {"lp": 18000, "db": -3}]]),
  dict(src=SONG, **{"from": real, "to": DUR + TAIL}, src_start=SRC_REAL, fade_out=0.0 if LOOP else 0.7),
]
sfx = []
add = lambda name, at, db, **kw: sfx.append(dict(src=fx(name), at=round(at, 4), db=db, **kw))
VEH = F.get("vehicle", False)                                   # cars, bikes, trains: engine rev + pass-by at the end
# 3D intro: the object -> glass -> dive -> inside part -> slowing
add("boom", 0.02, -3, duck=6)
if VEH: add("engine_rev", 0.15, -11, dur=2.6, fade_out=0.6)
add("whoosh1", 0.2, -12, dur=0.6)
add("swirl", b(6.4), -8, align="peak", lead_s=1.0, dur=1.3, fade_out=0.2)
add("whoosh2", b(8.0), -8, dur=0.7)
add("metal_hit", b(10.6), -8, duck=4, dur=1.2, fade_out=0.4)
add("ramp", slow0, -10, dur=1.2, fade_out=0.3)
add("swirl", J1 + b(0.75), -11, align="peak", lead_s=0.7, dur=0.9, fade_out=0.2)
# 2D: every hit event (film.json "hits") gets a hit; slow motion gets a heavier one
c0, c1 = F["clip_media_start"], (E["real"] or [chs[-1]["t0"]])[0] - 0.05
hits = sorted(t + OFF for k in F["hits"] for t in E["events"].get(k, []) if c0 + 0.3 < t < c1)
for i, t in enumerate(hits):
    fast = t >= x2 - 0.01
    if F.get("soft_hits"): add("clunk", t, -14 if fast else -9, duck=2)          # light machines (escalator steps, clocks)
    else:
        add(f"slam{i % 3 + 1}", t, -10 if fast else -5, dur=0.45 if fast else 0.9, fade_out=0.15, duck=3 if fast else 6)
        if not fast: add("burst", t + 0.02, -15, dur=0.6, fade_out=0.2)
for s in chs[1:]: add("whoosh1", s["t0"] + OFF, -11, dur=0.6)
add("flange", x2, -7, dur=0.8)
add("riser", real, -6, align="peak", lead_s=1.8, dur=2.0, fade_out=0.1)
add("thunder", real, -4, duck=8, dur=2.5, fade_out=0.8)
add("bass_hit", real, -4, duck=6)
# 3D outro
add("swirl", J2, -11, align="peak", lead_s=0.7, dur=0.9, fade_out=0.2)
add("scrape", J2 + b(3.2), -11, dur=1.0, fade_out=0.3)
add("swirl", J2 + b(5.4), -10, align="peak", lead_s=0.9, dur=1.1, fade_out=0.2)
if LOOP:
    if VEH: add("engine_rev", J2 + b(5.6), -8, dur=3.0, fade_out=0.8)
else:
    add("impact", J2 + b(10.2), -4, duck=6)
    if VEH:
        add("engine_rev", J2 + b(10.25), -5, dur=2.4, fade_out=0.5)
        add("passby", J2 + b(10.5) + 0.95, -4, align="peak", lead_s=1.2, dur=2.4, fade_out=0.6, duck=5)
if F.get("voice"):                                              # the viewer's voice-over: music ducks 8 dB under it
    sfx.append(dict(src=F["voice"], at=F.get("voice_at", 0.3), db=0, duck=8))
cues = dict(duration=round(DUR + TAIL, 4), lufs=-14, peak_db=-1.5, music=music, sfx=sfx,
            note=f"ast-pixel-bits {F['mode']}: {F['bpm']} BPM; 2D events shifted by OFF")
json.dump(cues, open(HERE / "cues.json", "w"), indent=1)
out = FILM / "assets" / "audio" / "soundtrack.m4a"; out.parent.mkdir(parents=True, exist_ok=True)
if LOOP:
    tmp = HERE / "soundtrack_tail.m4a"
    subprocess.run([sys.executable, str(K / "scripts" / "mix.py"), str(HERE / "cues.json"), str(tmp)], check=True)
    subprocess.run([sys.executable, str(K / "scripts" / "loop_audio.py"), str(tmp), str(out), str(DUR)], check=True)
else:
    subprocess.run([sys.executable, str(K / "scripts" / "mix.py"), str(HERE / "cues.json"), str(out)], check=True)
print(F["mode"], len(hits), "hits,", len(sfx), "sfx, music:", "own song" if F.get("song") else f"made in code ({F.get('mood', 'retro')})")
