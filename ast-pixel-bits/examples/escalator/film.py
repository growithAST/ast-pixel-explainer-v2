#!/usr/bin/env python3
"""Example - WHERE DO ESCALATOR STEPS GO?  (20 s, sound only, ast-pixel-bits 8-bit film)
Side cutaway of an escalator going up to the right (30 degrees): the closed step loop (upper run you stand on, the
hidden return run upside down underneath), the drive sprocket + motor at the top, the step chain, and the two tracks
(chain wheel track + trailer wheel track) that split on the slope (stair) and meet at the landings (flat plates).
Built with the 8-Bit Machines skill (created by TechCM), used unchanged; our patches below change two values at run time.
Run:  python3 film.py check | stills | all --out final.mp4
"""
import math, os, sys
_HERE = os.path.dirname(os.path.abspath(__file__))
_H = os.path.expanduser('~')
for _k in [os.environ.get('PIXELKIT', ''), os.path.join(_HERE, '..', '..', 'vendor', '8bit-machines')] + \
          [os.path.join(_H, d, 'skills', 'ast-pixel-bits', 'vendor', '8bit-machines') for d in ('.claude', '.gemini', '.agents', '.codex')]:
    if _k and os.path.isdir(os.path.join(_k, 'scripts', 'pixelkit')):
        sys.path.insert(0, os.path.join(_k, 'scripts')); break
else:
    sys.exit("8-Bit Machines not found: set PIXELKIT=<the ast-pixel-bits folder>/vendor/8bit-machines")
from pixelkit import *
import pixelkit.film as _pf
import pixelkit.hud as _hud

BPM = 107.7                  # the film's tempo: the default music is made at this BPM (own song: use the BPM beats.py measured)
BEAT = 60.0 / BPM
_pf.BAR = 8 * BEAT
BAR = _pf.BAR
_hud.Hud.title = lambda self, *a, **k: None          # the 3D hook carries the title

FLOOR = 44                    # lower floor
TOPF = -18                    # upper floor
SLOPE = math.radians(30)
PITCH = 13.0                  # step depth = chain pitch (0.4 m)
RS = 10.0                     # sprocket radius

# ---------- the step-chain loop (closed path, distance d runs: bottom landing -> up the slope -> top -> return) ----------
def _loop():
    yb_top, yt_top = FLOOR - 8, TOPF - 8      # chain height under the treads at the landings
    run = (yb_top - yt_top) / math.tan(SLOPE) # horizontal length of the slope
    x0 = -run / 2; x1 = run / 2; xb, xt = x0 - 14, x1 + 14   # sprocket centres x (short flat landings)
    up = [(xb, yb_top), (x0, yb_top), (x1, yt_top), (xt, yt_top)]
    cy_t, cy_b = yt_top + RS, yb_top + RS
    arc_t = [(xt + RS * math.sin(a), cy_t - RS * math.cos(a)) for a in [i * math.pi / 10 for i in range(1, 10)]]
    lo_t, lo_b = yt_top + 2 * RS, yb_top + 2 * RS
    down = [(xt, lo_t), (x1 + 6, lo_t), (x0 + 6, lo_b), (xb, lo_b)]
    arc_b = [(xb - RS * math.sin(a), cy_b + RS * math.cos(a)) for a in [i * math.pi / 10 for i in range(1, 10)]]
    pts = up + arc_t + down + arc_b
    for _ in range(2):                         # Chaikin: round the slope bends
        q = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            q += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        pts = q
    cum = [0.0]
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]; cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return pts, cum, (xb, cy_b), (xt, cy_t), (x0, x1)
PTS, CUM, SPB, SPT, (SX0, SX1) = _loop()
LEN = CUM[-1]
UPPER_END = None
def at_d(d):
    """point, tangent angle and 'upper run' flag at chain distance d"""
    d %= LEN
    lo, hi = 0, len(PTS)
    while hi - lo > 1:
        m = (lo + hi) // 2
        if CUM[m] <= d: lo = m
        else: hi = m
    a, b = PTS[lo], PTS[(lo + 1) % len(PTS)]; u = (d - CUM[lo]) / max(1e-6, CUM[lo + 1] - CUM[lo])
    x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
    return x, y, math.atan2(b[1] - a[1], b[0] - a[0])
def rise_at(x):
    """how far the two tracks are apart at x: 0 on the landings, full on the slope (the step riser height)"""
    return PITCH * math.tan(SLOPE) * clamp(min((x - SX0) / 14, (SX1 - x) / 14) + 0.5)
NSTEP = round(LEN / PITCH)
def upper_y(x):
    return lerp(FLOOR - 8, TOPF - 8, clamp((x - SX0) / (SX1 - SX0)))
def is_upper(x, y):
    return SPB[0] - 0.5 <= x <= SPT[0] + 0.5 and y < upper_y(x) + RS * 0.6
CX, CY = 0.0, (FLOOR + TOPF) / 2 - 6

show = Show(
    title=["WHERE DO", "ESCALATOR STEPS", "GO?"],
    stat=["0.5 M A SECOND:", "75 STEPS A MINUTE"],
    theme="navy", backdrop="grid", floor_y=FLOOR, length=20,
    rpm_real=75, rpm_idle=75, rpm_max=78, per_rev=1, unit="STEP/M", finale="",
    beats_per_bar=4,
    hook_cam=dict(x=CX, y=CY, zoom=1.05),
)
show.event("step", every=1.0, offset=0.0, sound="clunk", gain=0.55, pop="CLUNK", at="comb", shake=0.15)
show.event("link", every=0.5, offset=0.25, sound="tick", gain=0.18, shake=0)
show.drone(mult=0.8, gain=0.22, wave="saw")        # motor hum
show.chapter("HIDDEN HALF", ["MORE THAN HALF ARE HIDDEN", "RIDING BACK UPSIDE DOWN"], cam=dict(x=CX, y=CY, zoom=1.05),
             labels=[("STEPS YOU USE", "top", (-40, -34)), ("HIDDEN STEPS", "ret", (16, 36))])
show.chapter("MOTOR", ["A MOTOR TURNS THE SPROCKET", "CHAINS PULL THE WHOLE LOOP"], cam=dict(x=SPT[0] - 12, y=SPT[1] + 4, zoom=2.4),
             labels=[("MOTOR", "motor", (-26, 18)), ("SPROCKET", "spr", (14, -22)), ("STEP CHAIN", "chain", (-30, -22))])
show.chapter("TWO TRACKS", ["2 WHEELS, 2 TRACKS", "TRACKS SPLIT: PLATE TO STAIR"], cam=dict(x=SX0 + 4, y=FLOOR - 22, zoom=2.4),
             labels=[("CHAIN TRACK", "ctrack", (10, 22)), ("TRAILER TRACK", "ttrack", (-34, -24))])
show.chapter("FLAT AGAIN", ["TRACKS MEET AT THE TOP", "SO THE STEP LIES FLAT"], cam=dict(x=SX1 + 4, y=TOPF - 12, zoom=2.2),
             labels=[("COMB PLATE", "comb", (-16, -24))])


@show.machine
def draw(k, s):
    hide = s.kind == "chapter" and s.chapter == 0
    tracks = s.kind == "chapter" and s.chapter in (2, 3)
    shift = s.ang / 360.0 * PITCH                                     # chain travel: one step pitch per "rev"
    # the station hall behind (topic world): ceiling lights, pillars, posters, ticket gates
    for x in range(-150, 160, 36):
        k.rect(x, -112, 22, 2, "cream")
    for x in (-118, -36, 96):
        k.rect(x, -110, 7, 154 if x < 60 else 92, "bg2", "ink")
    for x, c in ((-82, "accent"), (-62, "accent2"), (-42, "accent")):       # high on the wall: only in the wide shots, never behind a caption
        k.rect(x, -88, 16, 22, "ink"); k.rect(x + 1, -87, 14, 20, c)
    for i in range(5):
        k.rect(-124 + i * 7, FLOOR - 10, 2, 10, "metal3", "ink"); k.rect(-125 + i * 7, FLOOR - 11, 4, 1.5, "accent")
    # floors and landings
    k.rect(SPB[0] - 90, FLOOR, 90 + SPB[0] - SPB[0] + 4, 40, "metal4", "ink"); k.rect(SPT[0] - 4, TOPF, 90, 8, "metal4", "ink")
    k.rect(SPT[0] - 4, TOPF + 8, 90, 100, "bg2")
    # truss (dark inside of the frame)
    xb, yb = SPB; xt, yt = SPT
    truss = [(xb - 16, FLOOR - 12), (SX0 - 4, FLOOR - 12), (SX1 - 4, TOPF - 12), (xt + 16, TOPF - 12),
             (xt + 16, TOPF + 26), (SX1 + 8, TOPF + 26), (SX0 + 10, FLOOR + 26), (xb - 16, FLOOR + 26)]
    k.poly(truss, "bg2", "ink")
    # the two tracks: chain-wheel track (the chain path) and trailer-wheel track (raised on the slope)
    up_pts = sorted([p for p in PTS if is_upper(*p)])
    if tracks:
        k.line([(x, y - rise_at(x) + 3) for x, y in up_pts], "accent", 1); k.mark("ttrack", SX0 + 30, FLOOR - 30)
        k.line([(x, y + 3) for x, y in up_pts], "accent2", 1); k.mark("ctrack", SX0 + 34, FLOOR - 14)
    # chain loop + sprockets
    k.line(PTS + [PTS[0]], "metal3", 1); k.mark("chain", SX1 - 10, TOPF - 2)
    k.stream(PTS + [PTS[0]], 40, (shift / LEN) % 1.0, "metal", 1)
    for (cx, cy), nm in ((SPB, "sprb"), (SPT, "spr")):
        P.gear(k, RS, 10, -math.degrees(shift / RS), fill="metal2", cx=cx, cy=cy); k.mark(nm, cx, cy)
    # motor at the top, chain to the sprocket
    mx, my = xt - 26, yt + 18
    k.rect(mx - 9, my - 6, 18, 12, "block2", "ink"); k.circle(mx + 9, my, 3, "metal", "ink")
    P.belt(k, mx + 9, my, 3, xt, yt, RS * 0.5, phase=(shift / 20) % 1, col="metal3", dots="cream", n=8)
    k.mark("motor", mx, my)
    # the steps
    for i in range(NSTEP):
        d = (i * LEN / NSTEP + shift) % LEN
        x, y, ang = at_d(d)
        top_run = is_upper(x, y)
        if top_run:
            r = rise_at(x - PITCH / 2)
            ty = y - 5                                                             # tread top
            body = [(x - PITCH + 0.5, ty), (x, ty), (x, ty + 3 + 0.3 * r), (x - PITCH + 0.5, ty + 3 + r)]
            k.poly(body, "metal2", "ink"); k.rect(x - PITCH + 1, ty - 1, PITCH - 1.5, 1, "accent")   # yellow edge
            k.circle(x - 1.5, y + 3, 1.3, "accent2" if tracks else "metal", "ink")                    # chain wheel
            k.circle(x - PITCH + 2, ty + 3 + r, 1.3, "accent" if tracks else "metal", "ink")         # trailer wheel
            if i == 3: k.mark("top", x, ty - 2)
        else:
            col = "fire" if hide else "metal3"
            with k.at(x, y, math.degrees(ang)):
                k.rect(-PITCH + 0.5, 2, PITCH - 1, 3, col, "ink")                               # upside down plate
                k.circle(-1.5, 0, 1.2, "metal", "ink")
            if i == NSTEP // 2 + 6: k.mark("ret", x, y + 4)
    # comb plate at the top landing
    k.rect(SPT[0] - 2, TOPF - 1, 6, 2, "cream", "ink"); k.mark("comb", SPT[0], TOPF - 3)
    # handrail + glass balustrade
    hr = [(x, y - 26) for x, y in up_pts[::2]]
    k.line(hr, "ink", 3); k.line(hr, "block", 2)
    # side panel: closed in the hook, opens as a cutaway, closes again at the end
    k.cover(truss, "block", s.cut, "ink")
    k.light(xt, yt, 70, 0.05)


if __name__ == "__main__":
    show.run()
