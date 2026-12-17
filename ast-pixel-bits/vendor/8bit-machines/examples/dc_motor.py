#!/usr/bin/env python3
"""Worked example 2 - WHY DOES A DC MOTOR SPIN?  (20 s, sound only) - a machine with no explosions:
the "event" is the commutator flipping the current, the real-speed sound is a drone (motor whine).
Run:  python3 dc_motor.py check | stills | all --out final.mp4
Created by TechCM.
"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from pixelkit import *

FLOOR = 104
show = Show(
    title=["WHY DOES A", "DC MOTOR", "SPIN?"], stat=["AT 12,000 RPM:", "1,200 FLIPS A SECOND"],
    theme="lab", backdrop="grid", floor_y=FLOOR, length=20,
    rpm_real=12000, rpm_idle=3000, rpm_max=15000,
    per_rev=6,                                   # 3 coils x 2 flips each per turn
    beats_per_bar=4, hook_cam=dict(x=0, y=14, zoom=1.7),
)
show.event("flip", every=1 / 6, offset=0.0, sound="zap", pop="FLIP!", at=lambda i: "brush.a" if i % 2 == 0 else "brush.b", shake=0.6)
show.event("push", every=1 / 6, offset=1 / 12, sound="thud", gain=0.7, shake=0)
show.drone(mult=1, gain=0.55, wave="saw")        # 200 Hz hum at 12,000 rpm ...
show.drone(mult=6, gain=0.18, wave="square")     # ... plus the 1,200 Hz commutator whine; both vanish in slow motion

show.chapter("ELECTROMAGNET", ["CURRENT TURNS EACH COIL", "INTO A MAGNET"], cam=dict(x=0, y=8, zoom=2.0),
             labels=[("COIL", "coil0", (36, -34)), ("MAGNET", "mag.n", (-10, -44)), ("BATTERY", "bat.plus", (-34, 20))])
show.chapter("PUSH AND PULL", ["LIKE POLES PUSH,", "OPPOSITE POLES PULL"], cam=dict(x=0, y=0, zoom=2.5))
show.chapter("THE FLIP", ["THE COMMUTATOR FLIPS THE", "CURRENT EVERY HALF TURN"], cam=dict(x=0, y=2, zoom=3.6),
             labels=[("BRUSH", "brush.a", (40, -20)), ("COMMUTATOR", "comm", (-36, 30))])
show.chapter("REAL SPEED", ["FLIP, PUSH, FLIP, PUSH:", "THAT IS THE MOTOR WHINE"], cam=dict(x=0, y=14, zoom=1.75))


@show.machine
def draw(k, s):
    flip = s.flash("flip", 0.10); live = [i for i in range(3) if abs(math.sin(math.radians(s.ang + i * 120))) > 0.34]
    P.stand(k, 78, FLOOR, plate="accent")
    with k.at(0, 20):
        k.ring(0, 0, 41, 35, "cream", "ink")                                   # the motor can, cut open
        P.arc_magnet(k, 35, 28, 135, 225, "N"); P.arc_magnet(k, 35, 28, -45, 45, "S")
        k.mark("mag.n", -31, -8); k.mark("mag.s", 31, -8)
        if s.slow: P.field(k, -26, 26, 0, 5, 40, s.t * 0.5)                    # field from N to S, only when there is time to see it
        P.armature(k, 25, 3, s.ang, live); a0 = math.radians(s.ang); k.mark("coil0", 14 * math.cos(a0), 14 * math.sin(a0))
        P.commutator(k, 7, 3, s.ang + 60); k.mark("comm", 0, 0)
        with k.at(0, -10.5, -90): P.brush(k, 0, 0, 6, 4, flip, 1)                # brushes above and below the commutator, springs pointing outwards
        with k.at(0, 10.5, 90): P.brush(k, 0, 0, 6, 4, flip, 1)
        k.mark("brush.a", 0, -10); k.mark("brush.b", 0, 10)
        k.cover([(42 * math.cos(i * math.tau / 40), 42 * math.sin(i * math.tau / 40)) for i in range(40)], "block", s.cut, "ink")
        if s.cut < 0.5:
            k.ring(0, 0, 42, 38, "block2", "ink"); k.circle(0, 0, 6, "metal", "ink"); k.rect(-16, 14, 32, 9, "cream", "ink")
            k.thick(0, 0, 5 * math.cos(a0), 5 * math.sin(a0), 1.5, "accent")       # a mark on the shaft so the spin shows from outside
    # battery and wires: dots travel while current flows (drawn as a schematic, so they may cross the rotor)
    P.battery(k, 0, 84, 18, 10, "bat"); ph = (s.t * (0.6 if s.slow else 3.0)) % 1.0
    P.wire(k, [(-9, 84), (-54, 84), (-54, -28), (0, -28), (0, 6)], ph, "red")
    P.wire(k, [(0, 34), (0, 66), (34, 66), (34, 84), (11, 84)], ph, "copper")
    k.light(0, 14, 60, 0.08 + 0.2 * flip)


if __name__ == "__main__":
    show.run()
