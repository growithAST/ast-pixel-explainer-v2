#!/usr/bin/env python3
"""Worked example 1 - HOW DOES A 4-STROKE ENGINE WORK?  (20 s, sound only: 6 bars = hook + 4 chapters + finale)

Copy this file's structure for every new film: describe the Show, add events, add chapters, draw the machine.
Run:  python3 engine_4stroke.py check | stills | all --out final.mp4
Created by TechCM.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))      # in a project made by new_film.py this line already points at the skill
from pixelkit import *

# ---- sound-only film or voiceover film: the same file does both ----------------------------------------------------
VOICE = None                 # sound only. For a voiceover film: VOICE = "voice.mp3" (the user's upload, saved next to this file)
T = timing.Timing.load(str(Path(__file__).with_name("timing.json"))) if VOICE else None      # made by scripts/align.py

FLOOR = 104
show = Show(
    voice=(str(Path(__file__).with_name(VOICE)) if VOICE else None), timing=T,
    title=["HOW DOES A", "4-STROKE", "ENGINE WORK?"],                       # 2-3 lines, max 15 letters each; the middle line is the accent
    stat=["AT 6,000 RPM:", "50 BANGS A SECOND"],                              # one real number that makes people stay
    theme="navy", backdrop="brick", floor_y=FLOOR, length=20,
    rpm_real=6000, rpm_idle=1200, rpm_max=7500,                               # hook speed, explaining speed, finale red line
    per_rev=0.5,                                                              # main events per revolution: one bang every 2 turns
    beats_per_bar=2,                                                          # 2 bangs per bar in the first slow chapter: one full cycle = 1.7 s
    hook_cam=dict(x=4, y=12, zoom=1.7),
)

# What happens each cycle (in revolutions; 0 = the moment it fires). The same events drive sound, flashes, pops and shake.
show.event("fire", every=2, offset=0.0, sound="bang", pop="BANG!", at="c.chamber")
show.event("blow", every=2, offset=0.5, sound="puff", gain=0.8, shake=0)          # each stroke has its own sound, so one cycle
show.event("suck", every=2, offset=1.0, sound="whoosh", gain=0.6, shake=0)        # is heard as a four-step beat: bang, puff, whoosh, thud
show.event("squeeze", every=2, offset=1.5, sound="thud", gain=0.5, shake=0)
show.event("valve", every=0.5, offset=0.47, sound="tick", gain=0.35, shake=0)
show.strip(["BANG", "BLOW", "SUCK", "SQUEEZE"], every=2, offset=0.0, title="4 STROKES")

# say = which voiceover sentence a chapter belongs to (sentence 0 is the hook). Ignored in a sound-only film,
# where `bars` sets the length instead (1 bar = 3.33 s; a 20 s film = hook + 4 bars of chapters + finale).
show.chapter("FOUR STROKES", ["ONE BANG NEEDS", "FOUR PISTON STROKES"], say=1, cam=dict(x=2, y=4, zoom=2.0),
             labels=[("SPARK PLUG", "c.plug", (34, -16)), ("PISTON", "c.crown", (-46, 10)), ("CRANK", "c.pin", (40, 22))])
show.chapter("SUCK + SQUEEZE", ["FUEL AND AIR GO IN,", "THEN GET SQUEEZED 10X"], say=2, cam=dict(x=0, y=-10, zoom=3.0),
             labels=[("INTAKE VALVE", "c.intake", (-12, -30))], bang=True)
show.chapter("BANG + BLOW", ["THE BANG SHOVES IT DOWN,", "THEN SMOKE GETS PUSHED OUT"], say=3, cam=dict(x=6, y=0, zoom=2.3),
             labels=[("EXHAUST", "c.exhaust", (20, -26))])
show.chapter("REAL SPEED", ["2 CRANK TURNS = 1 BANG.", "THE FLYWHEEL DOES THE REST"], say=4, cam=dict(x=4, y=12, zoom=1.75))


@show.machine
def draw(k, s):
    cyc = s.rev % 2.0                                  # where the cylinder is in its 4-stroke cycle
    fire = s.flash("fire", 0.12)
    P.stand(k, 74, FLOOR, plate="accent")
    # exhaust: header, tail pipe, puffs in slow motion, a flame at real speed
    heat = clamp(s.flash("blow", 0.6) * 0.8 + (0.0 if s.slow else 0.7))
    P.pipe(k, [(23, -7), (40, -7), (49, 4), (49, 56), (62, 68)], 6, "metal3", glow=heat)
    for i, age in s.show.tracks["blow"].recent(s.t, 0.8):
        k.burst(64, 70, age, 10, 36, "smoke", seed=i + 1, ang=38, spread=55, life=0.8, size=2)
    if not s.slow: k.flame(64, 70, 38, 13, 0.85, 3)
    # intake: runner and air box
    P.pipe(k, [(-23, -7), (-38, -7)], 6, "metal3")
    k.box(-47, -7, 14, 18, "block", "ink")
    for i in range(4): k.rect(-53, -14 + i * 4, 12, 1, "block2")
    if cyc > 1.0 and cyc < 1.5: k.stream([(-62, -7), (-40, -7), (-24, -7)], 6, s.t * 1.6, "fuel", 1)
    # crankcase, flywheel, crank, cylinder
    with k.at(0, 46):
        P.wheel(k, 30, s.ang, 6, "metal4", "ink", "metal3")
        k.ring(0, 0, 27, 22.5, "cream", "ink")
        P.crank(k, s.ang, 11, 17)
        P.cylinder(k, s.ang, cyc, bore=24, stroke=22, rod=36, flash=fire, name="c")
        # the outside of the engine: dissolves away as the cutaway opens (s.cut 0 -> 1) and comes back in the finale
        k.cover([(-17, -72), (17, -72), (17, -24), (22, -18), (27, 0), (22, 18), (0, 28), (-22, 18), (-27, 0), (-22, -18), (-17, -24)], "block", s.cut, "ink")
        if s.cut < 0.5:
            for i in range(7): k.rect(-21, -67 + i * 6, 42, 3, "block2", "ink")              # cooling fins
            k.rect(-2, -80, 4, 9, "white", "ink"); k.rect(-12, -70, 3, 44, "accent2")           # plug top, a highlight
            k.circle(0, 0, 10, "block2", "ink"); k.circle(0, 0, 4, "metal", "ink"); P.bolts(k, [(-17, -8), (17, -8), (-13, 16), (13, 16)])
    k.light(0, -10, 70, 0.10 + 0.25 * fire)            # the wall behind lights up with every bang


if __name__ == "__main__":
    show.run()
