"""Dump the film's own clock (segments, bangs, strokes) to events.json for the cue sheet."""
import json, runpy, sys
from pathlib import Path
m = runpy.run_path(str(Path(__file__).with_name("film.py")), run_name="dump")
show = m["show"]; show.dir = Path(__file__).parent; show.build()
out = dict(beat=m["BEAT"], bar=m["BAR"], dur=show.dur, slow_t=show.slow_t,
           segs=[dict(kind=s["kind"], t0=s["t0"], t1=s["t1"]) for s in show.segs],
           x2=list(show.x2_times), real=list(show.real_times),
           events={k: [float(t) for t in tr.times] for k, tr in show.tracks.items()})
json.dump(out, open(show.dir / "events.json", "w"), indent=1)
b = out["beat"]
for k, ts in out["events"].items():
    print(k, len(ts), "events; first in the chapters:", [f"{t:.3f}" for t in ts if t >= out["segs"][1]["t0"]][:4])
print("slow_t", out["slow_t"], "x2", out["x2"], "real", out["real"])
