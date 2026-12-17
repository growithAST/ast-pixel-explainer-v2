#!/usr/bin/env python3
"""Worked example 3 - WHY IS A V-TWIN SO LUMPY?  (40 s, sound only: 12 bars = hook + 10 bars of chapters + finale)
Shows: several cylinders on one crank, banked with k.at(), one event per cylinder panned left / right,
chapters longer than one bar, speeds set by hand, a second camera move inside a chapter.
Run:  python3 v_twin.py check | stills | all --out final.mp4
Created by TechCM.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from pixelkit import *

FLOOR = 106
BANK = 22.5                      # each cylinder leans 22.5 degrees from vertical: a 45-degree V
show = Show(
    title=["WHY IS A", "V-TWIN", "SO LUMPY?"], stat=["AT 5,000 RPM:", "83 BANGS A SECOND"],
    theme="garage", backdrop="brick", floor_y=FLOOR, length=40,
    rpm_real=5000, rpm_idle=800, rpm_max=6000,
    per_rev=1,                   # two bangs every two turns
    beats_per_bar=4, hook_cam=dict(x=0, y=10, zoom=1.55),
)
# Both rods share one crankpin, so the pistons reach the top 45 degrees apart. The front cylinder fires at 0 turns,
# the rear one 405 degrees later (1.125 turns), then 315 degrees pass until the front fires again: short gap, long gap.
show.event("front", every=2, offset=0.0, sound="bang", pan=-0.45, pop="BANG!", at="f.chamber")
show.event("rear", every=2, offset=1.125, sound="bang", pan=0.45, pop="BANG!", at="r.chamber")
show.event("valves", every=0.5, offset=0.3, sound="tick", gain=0.3, shake=0)
show.strip(["FRONT", "REAR"], every=2, offset=0.0, title="WHO FIRES")       # lights the half-cycle each cylinder owns (uneven on purpose in sound)

show.chapter("TWO CYLINDERS", ["A V-TWIN: TWO CYLINDERS", "45 DEGREES APART"], bars=1, speed=1, cam=dict(x=0, y=-4, zoom=1.9),
             labels=[("FRONT", "f.top", (-30, -18)), ("REAR", "r.top", (30, -18))])
show.chapter("ONE CRANKPIN", ["BOTH RODS SHARE", "ONE CRANKPIN"], bars=2, speed=1, cam=dict(x=0, y=34, zoom=3.0),
             cam2=(0.55, dict(x=0, y=6, zoom=2.0)), labels=[("CRANKPIN", "pin", (-52, 26))])
show.chapter("UNEVEN BANGS", ["THE GAPS: 315 DEGREES,", "THEN 405 DEGREES"], bars=2, speed=1, cam=dict(x=0, y=-8, zoom=2.3))
show.chapter("FASTER", ["SHORT GAP, LONG GAP:", "BANG-BANG... PAUSE"], bars=1, speed=2, cam=dict(x=0, y=0, zoom=2.0))
show.chapter("FASTER STILL", ["SPEED IT UP AND IT", "STARTS TO GALLOP"], bars=1, speed=4, cam=dict(x=0, y=4, zoom=1.8))
show.chapter("THE PRICE", ["UNEVEN BANGS SHAKE", "THE WHOLE BIKE"], bars=1, speed=6, cam=dict(x=0, y=8, zoom=1.65))
show.chapter("REAL SPEED", ["AT IDLE: 13 BANGS A SECOND", "THAT LOPING V-TWIN BEAT"], bars=2, speed="real", cam=dict(x=0, y=10, zoom=1.55))


@show.machine
def draw(k, s):
    P.stand(k, 80, FLOOR, plate="accent")
    with k.at(0, 52):
        P.wheel(k, 31, s.ang, 6, "metal4", "ink", "metal3"); k.ring(0, 0, 28, 23, "cream", "ink")
        px, py = P.crank(k, s.ang - BANK, 10, 16); k.mark("pin", px, py)      # at 0 turns the pin lines up with the front cylinder: it fires
        for name, bank, off in (("f", -BANK, 0.0), ("r", BANK, 1.125)):
            with k.at(0, 0, bank):
                c = P.cylinder(k, s.ang - BANK - bank, (s.rev - off) % 2.0, bore=20, stroke=20, rod=34,
                               flash=s.flash("front" if name == "f" else "rear", 0.12), name=name, seed=3 if name == "f" else 9)
                ex = c["exhaust"] if name == "r" else c["intake"]                # each exhaust leaves on the outer side of the V
                if s.flash("front" if name == "f" else "rear", 0.5) > 0.3 and s.slow:
                    k.burst(ex[0] + (8 if name == "r" else -8), ex[1], s.since("front" if name == "f" else "rear") - 0.25, 7, 26, "smoke", seed=5,
                            ang=0 if name == "r" else 180, spread=50, life=0.6, size=1.6)
        k.circle(px, py, 3.4, "copper", "ink")                                  # both big ends on the one pin
        k.cover([(-34, -70), (-12, -80), (0, -40), (12, -80), (34, -70), (24, -22), (29, 0), (22, 20), (0, 29), (-22, 20), (-29, 0), (-24, -22)], "block", s.cut, "ink")
        if s.cut < 0.5:
            for b in (-BANK, BANK):
                with k.at(0, 0, b):
                    for i in range(6): k.rect(-15, -74 + i * 6, 30, 3, "metal3", "ink")
            k.circle(0, 0, 11, "metal3", "ink"); k.circle(0, 0, 4, "metal", "ink")
    k.light(0, -6, 80, 0.08 + 0.22 * max(s.flash("front", 0.12), s.flash("rear", 0.12)))


if __name__ == "__main__":
    show.run()
