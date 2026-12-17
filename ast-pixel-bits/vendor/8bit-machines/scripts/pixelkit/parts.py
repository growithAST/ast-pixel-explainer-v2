"""pixelkit.parts - machine parts with real kinematics, drawn as cutaways in the 8-bit look.

Every part draws around its own origin in local units; place it with `with k.at(x, y, ang):`. Angles are degrees.
Section faces (metal that has been "cut") are cream, moving metal is grey, rods are copper, fresh charge is blue,
fire is orange/yellow, exhaust is grey smoke: keep these roles in every film so viewers learn them once.
Build any machine not listed here from these parts plus k.poly / k.box / k.circle / k.ring / k.thick.
Created by TechCM.
"""
import math
from .core import clamp, lerp, rnd, smooth, mix

TAU = math.tau


# ------------------------------------------------------------------ kinematics (pure maths, use them freely)
def slider(theta_deg, r, rod):
    """Crank-slider: distance from the crank centre to the piston pin. theta 0 = top dead centre."""
    th = math.radians(theta_deg); return r * math.cos(th) + math.sqrt(max(0.0, rod * rod - (r * math.sin(th)) ** 2))


def bump(c, a, b, soft=0.25):
    """0..1 lift that opens at a and closes at b (same units as c) with eased flanks - cam and valve profiles."""
    if b < a: b += 1e9
    if c <= a or c >= b: return 0.0
    u = (c - a) / (b - a); e = soft
    return smooth(u / e) if u < e else smooth((1 - u) / e) if u > 1 - e else 1.0


def stroke_of(cycle):
    """4-stroke cycle position (0..2 revolutions, 0 = firing) -> (name, progress 0..1)."""
    c = cycle % 2.0
    if c < 0.5: return "power", c / 0.5
    if c < 1.0: return "exhaust", (c - 0.5) / 0.5
    if c < 1.5: return "intake", (c - 1.0) / 0.5
    return "compression", (c - 1.5) / 0.5


# ------------------------------------------------------------------ piston engines
def crank(k, theta_deg, r=10, web=None, pin=3.0, fill="metal3", weight="metal4", hub="metal"):
    """Crank web with counterweight and crank pin. theta 0 = pin straight up the cylinder axis. Returns the pin (x, y)."""
    web = web or r + 5; th = math.radians(theta_deg); px, py = r * math.sin(th), -r * math.cos(th)
    k.circle(0, 0, web, fill, "ink")
    k.circle(0, 0, web * 0.96, weight, None, a0=theta_deg + 90 - 62 + 90, a1=theta_deg + 90 + 62 + 90)      # counterweight opposite the pin
    k.circle(0, 0, 2.6, hub, "ink"); k.circle(px, py, pin, hub, "ink")
    return px, py


def cylinder(k, theta_deg, cycle, bore=20, stroke=20, rod=32, flash=0.0, name=None, seed=1, valves=True, plug=True,
             wall="cream", piston="metal", rod_col="copper", head="metal4", draw_rod=True, charge="fuel"):
    """One cutaway cylinder of a 4-stroke engine. Crank centre at the origin, cylinder pointing up (rotate with k.at).

    theta_deg  crank angle measured from this cylinder's own axis (0 = piston at the top)
    cycle      where this cylinder is in its 4-stroke cycle, in revolutions 0..2 (0 = it fires)
    flash      0..1 brightness of the combustion flash (use s.flash('track'))
    name       if given, marks "<name>.plug", ".chamber", ".crown", ".pin", ".intake", ".exhaust" for labels and pops
    Returns the same points as a dict of local (x, y).
    """
    r = stroke / 2.0; d = slider(theta_deg, r, rod); th = math.radians(theta_deg); px, py = r * math.sin(th), -r * math.cos(th)
    ph = bore * 0.62; crown = -d - ph * 0.5; top_tdc = -(r + rod) - ph * 0.5; roof = top_tdc - 2.5; hw = bore / 2.0
    liner_bot = -(rod - r) + ph * 0.3; wt = 3.0; head_h = 11.0
    st, pr = stroke_of(cycle)
    # liner (section faces) and the bore behind the piston
    k.rect(-hw, roof, bore, liner_bot - roof, "ink")
    k.rect(-hw - wt, roof, wt, liner_bot - roof, wall, "ink"); k.rect(hw, roof, wt, liner_bot - roof, wall, "ink")
    for i in range(4):                                                         # cooling fins
        fy = roof + 3 + i * 5.5
        if fy < liner_bot - 3: k.rect(-hw - wt - 2.5, fy, 2.5, 2, wall); k.rect(hw + wt, fy, 2.5, 2, wall)
    # charge in the chamber
    ch_h = max(0.5, crown - roof)
    if st == "power":
        n = int(lerp(22, 7, pr)); k.gas(-hw + 1.5, roof + 1, bore - 3, ch_h - 1, n, "fire" if pr < 0.6 else "ember", seed, 1.2, 1.6, "fire2" if pr < 0.35 else "ember", 3)
        k.glow(0, roof + ch_h * 0.5, bore * 1.15, "fire2", flash * 0.85); k.glow(0, roof + ch_h * 0.5, bore * 0.8, "fire", 0.45 * (1 - pr))
    elif st == "exhaust":
        k.gas(-hw + 1.5, roof + 1, bore - 3, ch_h - 1, int(lerp(13, 2, pr)), "smoke", seed + 1, 1.0, 1.6, None, 2)
    elif st == "intake":
        k.gas(-hw + 1.5, roof + 1, bore - 3, ch_h - 1, int(lerp(2, 16, pr)), charge, seed + 2, 1.0, 1.3, "fuel2", 2)
    else:
        k.gas(-hw + 1.5, roof + 1, bore - 3, ch_h - 1, 16, charge if pr < 0.6 else "fuel2", seed + 2, 0.6, 1.3, "fuel2", 3)
        k.glow(0, roof + ch_h * 0.5, bore * 0.7, "fuel", 0.25 * pr)
    # connecting rod, piston
    if draw_rod:
        k.thick(px, py, 0, -d, 3.4, rod_col, "ink"); k.circle(px, py, 3.2, rod_col, "ink")
    k.rect(-hw + 0.5, crown, bore - 1, ph, piston, "ink")
    k.rect(-hw + 0.5, crown + 2, bore - 1, 1, "metal3"); k.rect(-hw + 0.5, crown + 4.5, bore - 1, 1, "metal3")     # rings
    k.circle(0, -d, 2.2, "metal2", "ink")
    # head with valves, ports and plug
    k.rect(-hw - wt, roof - head_h, bore + 2 * wt, head_h, head, "ink")
    k.rect(-hw - wt, roof - 1.5, bore + 2 * wt, 1.5, wall)
    lift_in = bump(cycle % 2.0, 0.97, 1.56) * 3.2; lift_ex = bump(cycle % 2.0, 0.44, 1.03) * 3.2
    ix, ex = -hw * 0.52, hw * 0.52
    if valves:
        for vx, lift, col in ((ix, lift_in, "fuel"), (ex, lift_ex, "copper")):
            k.rect(vx - 0.6, roof - head_h - 5 + lift, 1.2, head_h + 5, "metal", None)                 # stem
            k.rect(vx - 3.2, roof - 0.5 + lift, 6.4, 1.6, col, "ink")                                   # poppet head
            k.rect(vx - 2.2, roof - head_h - 6 + lift, 4.4, 1.5, "metal2", "ink")                       # retainer
        k.rect(-hw - wt - 6, roof - head_h + 2, 7, 5, "ink"); k.rect(hw + wt - 1, roof - head_h + 2, 7, 5, "ink")   # ports
        if lift_in > 0.6: k.stream([(-hw - wt - 6, roof - head_h + 4.5), (ix - 3, roof - head_h + 4.5), (ix - 2, roof + 2)], 5, k.t * 1.5, charge, 1)
        if lift_ex > 0.6: k.stream([(ex + 2, roof + 2), (ex + 3, roof - head_h + 4.5), (hw + wt + 6, roof - head_h + 4.5)], 5, k.t * 1.5, "smoke", 1)
    if plug:
        k.rect(-1.4, roof - head_h - 6, 2.8, head_h + 5, "white", "ink"); k.rect(-0.6, roof - 1.5, 1.2, 2.5, "metal")
        if flash > 0.25: k.glow(0, roof + 1.5, 7, "white", flash); k.dot(0, roof + 2, "white", 2)
    pts = dict(plug=(0, roof - head_h - 6), chamber=(0, roof + min(ch_h, 10) * 0.5), crown=(0, crown), pin=(px, py), wrist=(0, -d),
               intake=(-hw - wt - 6, roof - head_h + 4.5), exhaust=(hw + wt + 6, roof - head_h + 4.5), top=(0, roof - head_h), roof=(0, roof))
    if name:
        for key, (x, y) in pts.items(): k.mark(f"{name}.{key}", x, y)
    return pts


def wankel(k, shaft_deg, R=34, e=5.0, flash=0.0, name=None, seed=3, housing="cream", rotor="metal"):
    """Rotary (Wankel) engine section. shaft_deg = eccentric shaft angle; the rotor turns at one third of it.
    R = rotor radius, e = eccentricity. Marks "<name>.plug", ".intake", ".exhaust", ".rotor"."""
    a = math.radians(shaft_deg)
    def epi(t, grow=0.0): return ((R + grow) * math.cos(t) + e * math.cos(3 * t), (R + grow) * math.sin(t) + e * math.sin(3 * t))
    outer = [epi(i * TAU / 72, 7.0) for i in range(72)]; inner = [epi(i * TAU / 72, 1.0) for i in range(72)]
    k.poly(outer, housing, "ink"); k.poly(inner, "ink")
    cx, cy = e * math.cos(a), e * math.sin(a); ra = a / 3.0
    apex = [(cx + R * math.cos(ra + i * TAU / 3), cy + R * math.sin(ra + i * TAU / 3)) for i in range(3)]
    # the three chambers: colour by where each one is around the housing (intake top-left -> compress -> fire right -> exhaust)
    for i in range(3):
        mid = ra + (i + 0.5) * TAU / 3; ang = math.degrees(mid) % 360
        mx, my = cx + R * 0.86 * math.cos(mid), cy + R * 0.86 * math.sin(mid)
        if 200 <= ang < 320: k.gas(mx - 6, my - 4, 12, 8, 8, "fuel", seed + i, 1, 1, None, 2)
        elif ang >= 320 or ang < 40: k.gas(mx - 5, my - 4, 10, 8, 10, "fuel2", seed + i, 0.6, 1, "fuel", 3)
        elif 40 <= ang < 130:
            k.gas(mx - 6, my - 4, 12, 8, 10, "fire", seed + i, 1.2, 2, "fire2", 3); k.glow(mx, my, 16, "fire", 0.5)
        else: k.gas(mx - 6, my - 4, 12, 8, 6, "smoke", seed + i, 1, 2, None, 2)
    # rotor: three bowed flanks
    pts = []
    for i in range(3):
        a0 = ra + i * TAU / 3; a1 = a0 + TAU / 3
        for j in range(8):
            t = a0 + (a1 - a0) * j / 8; bow = 1 - 0.12 * math.sin(math.pi * j / 8)
            pts.append((cx + R * bow * math.cos(t), cy + R * bow * math.sin(t)))
    k.poly(pts, rotor, "ink")
    k.circle(cx, cy, R * 0.42, "metal2", "ink"); gear(k, R * 0.30, 14, shaft_deg / 3, "metal3", cx=cx, cy=cy, hub=0)
    k.circle(0, 0, R * 0.16, "metal4", "ink"); k.circle(cx * 0.6, cy * 0.6, 1.5, "white")
    for i, (x, y) in enumerate(apex): k.circle(x, y, 1.6, "accent" if i == 0 else "white", "ink")
    sp = epi(0, 1.0); k.rect(sp[0], sp[1] - 2, 9, 4, "white", "ink")
    if flash > 0.2: k.glow(sp[0] - 3, sp[1], 14, "fire2", flash)
    if name:
        k.mark(f"{name}.plug", sp[0] + 9, sp[1]); k.mark(f"{name}.rotor", cx, cy)
        ip = epi(math.radians(235), 4); xp = epi(math.radians(125), 4); k.mark(f"{name}.intake", *ip); k.mark(f"{name}.exhaust", *xp)
    return dict(center=(cx, cy), apex=apex, plug=sp)


# ------------------------------------------------------------------ rotating parts
def gear(k, r, teeth, ang=0.0, fill="metal2", cx=0.0, cy=0.0, hub=None, depth=None, line="ink"):
    """Spur gear. r = pitch radius. Two gears mesh when their centres are r1 + r2 apart and
    ang2 = -ang1 * teeth1 / teeth2 + 180 / teeth2 (+ the angle of the line between centres, see gear_mesh)."""
    depth = depth or max(1.6, r * 0.16); pts = []; n = teeth
    for i in range(n):
        a = math.radians(ang) + i * TAU / n; w = TAU / n
        for da, rr in ((-0.25, r - depth * 0.5), (-0.13, r + depth * 0.5), (0.13, r + depth * 0.5), (0.25, r - depth * 0.5)):
            pts.append((cx + rr * math.cos(a + da * w), cy + rr * math.sin(a + da * w)))
    k.poly(pts, fill, line)
    hub = r * 0.28 if hub is None else hub
    if hub > 0:
        k.circle(cx, cy, hub, "metal4", "ink")
        k.rect(cx + math.cos(math.radians(ang)) * hub * 0.5 - 0.5, cy + math.sin(math.radians(ang)) * hub * 0.5 - 0.5, 1.5, 1.5, "white")


def gear_mesh(ang1, teeth1, teeth2, line_deg=0.0):
    """Angle for gear 2 so its teeth mesh with gear 1 (centres along a line at line_deg from gear 1 to gear 2)."""
    return 180.0 + line_deg - (ang1 - line_deg) * teeth1 / teeth2 + 180.0 / teeth2


def wheel(k, r, ang=0.0, spokes=5, rim="metal3", fill="metal4", hub="metal"):
    """Flywheel / pulley / wheel with spokes so its rotation reads."""
    k.circle(0, 0, r, rim, "ink"); k.circle(0, 0, r * 0.8, fill, None)
    for i in range(spokes):
        a = math.radians(ang) + i * TAU / spokes; k.thick(0, 0, r * 0.8 * math.cos(a), r * 0.8 * math.sin(a), max(1.2, r * 0.1), rim)
    k.circle(0, 0, r * 0.22, hub, "ink"); a = math.radians(ang); k.dot(r * 0.62 * math.cos(a), r * 0.62 * math.sin(a), "accent", 2)


def fan(k, r, blades=6, ang=0.0, fill="metal", hub="metal3", sweep=28):
    """Fan / impeller / turbine wheel (curved blades). Use two of them on one shaft for a turbocharger."""
    for i in range(blades):
        a = ang + i * 360.0 / blades; pts = []
        for j in range(6):
            u = j / 5; rr = lerp(r * 0.2, r, u); aa = math.radians(a + sweep * u); pts.append((rr * math.cos(aa), rr * math.sin(aa)))
        for j in range(5, -1, -1):
            u = j / 5; rr = lerp(r * 0.2, r, u); aa = math.radians(a + sweep * u + 22 * (1 - u * 0.5)); pts.append((rr * math.cos(aa), rr * math.sin(aa)))
        k.poly(pts, fill, "ink")
    k.circle(0, 0, r * 0.24, hub, "ink")


def bearing(k, r_out, r_in, balls=8, ang=0.0):
    k.ring(0, 0, r_out, r_out * 0.86, "metal2", "ink"); k.ring(0, 0, r_in * 1.16, r_in, "metal2", "ink"); rm = (r_out * 0.86 + r_in * 1.16) / 2
    for i in range(balls):
        a = math.radians(ang * 0.4) + i * TAU / balls; k.circle(rm * math.cos(a), rm * math.sin(a), (r_out * 0.86 - r_in * 1.16) * 0.42, "white", "ink")


def cam(k, base, lift, ang=0.0, fill="metal2"):
    """Egg-shaped cam lobe. Its follower sits at base + cam_lift(...) from the centre."""
    pts = []
    for i in range(36):
        a = i * TAU / 36; d = (math.degrees(a) - ang + 180) % 360 - 180
        pts.append(((base + lift * bump(d, -60, 60, 0.5)) * math.cos(a), (base + lift * bump(d, -60, 60, 0.5)) * math.sin(a)))
    k.poly(pts, fill, "ink"); k.circle(0, 0, base * 0.35, "metal4", "ink")


def cam_lift(ang, toward=270.0, lift=4.0):
    """Lift of a follower placed at direction `toward` (degrees; 270 = straight up) for cam(...) at angle ang."""
    d = (toward - ang + 180) % 360 - 180; return lift * bump(d, -60, 60, 0.5)


def belt(k, x1, y1, r1, x2, y2, r2, phase=0.0, col="ink", dots="cream", n=14):
    """Belt or chain around two pulleys (draw the pulleys yourself). phase 0..1 moves the links."""
    d = math.hypot(x2 - x1, y2 - y1) or 1e-6; base = math.atan2(y2 - y1, x2 - x1); al = math.acos(clamp((r1 - r2) / d, -1, 1))
    A1, A2 = base + al, base - al; loop = []
    for i in range(13): a = A1 + (TAU - 2 * al) * i / 12; loop.append((x1 + r1 * math.cos(a), y1 + r1 * math.sin(a)))      # round the back of pulley 1
    for i in range(13): a = A2 + (2 * al) * i / 12; loop.append((x2 + r2 * math.cos(a), y2 + r2 * math.sin(a)))            # round the front of pulley 2
    loop.append(loop[0]); k.line(loop, col, 1.6); k.stream(loop, n, phase, dots, 1)


# ------------------------------------------------------------------ structure, plumbing, springs
def pipe(k, pts, w=5, fill="metal3", line="ink", glow=0.0, hot="copper"):
    """Pipe along a polyline (exhaust headers, hoses, ducts). glow 0..1 heats it (colour + light)."""
    col = mix(k.col(fill), k.col(hot), clamp(glow)) if glow > 0.05 else fill
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]): k.thick(x0, y0, x1, y1, w + 2, line)
    for x, y in pts[1:-1]: k.circle(x, y, w / 2 + 1, line)
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]): k.thick(x0, y0, x1, y1, w, col)
    for x, y in pts[1:-1]: k.circle(x, y, w / 2, col)
    if glow > 0.05:
        for x, y in pts: k.glow(x, y, w * 2.2, "fire", glow * 0.35)


def spring(k, x0, y0, x1, y1, coils=6, w=4, col="metal"):
    """Zig-zag coil spring between two points - it stretches and squeezes with them."""
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) or 1e-6; nx, ny = -dy / L, dx / L; pts = [(x0, y0)]
    for i in range(coils * 2):
        u = (i + 0.5) / (coils * 2); s = w / 2 * (1 if i % 2 == 0 else -1); pts.append((x0 + dx * u + nx * s, y0 + dy * u + ny * s))
    pts.append((x1, y1)); k.line(pts, col, 1)


def ram(k, length=40, bore=10, ext=0.5, body="metal3", rod="metal", fluid="water", name=None):
    """Hydraulic / pneumatic cylinder lying along +x from the origin. ext 0..1 = how far the rod is out."""
    k.rect(0, -bore / 2 - 1.5, length, bore + 3, body, "ink"); k.rect(1.5, -bore / 2, length - 3, bore, "ink")
    px = 2 + (length - 8) * ext; k.rect(1.5, -bore / 2, px - 1.5, bore, fluid)
    k.rect(px, -bore / 2, 3, bore, "metal2", "ink"); k.rect(px + 3, -1.5, length - px + 10 * ext + 4, 3, rod, "ink")
    if name: k.mark(f"{name}.piston", px, 0); k.mark(f"{name}.tip", length + 10 * ext + 4, 0)
    return px


def tank(k, x, y, w, h, level=0.6, liquid="water", wall="metal3", bubbles=0):
    """Open-section tank with a liquid level (fuel, coolant, oil, water)."""
    k.rect(x, y, w, h, "ink", wall, 1); lv = h * clamp(level); k.rect(x + 1, y + h - lv, w - 2, lv - 1, liquid)
    if bubbles: k.gas(x + 1, y + h - lv, w - 2, max(1, lv - 1), bubbles, "white", 7, 1.2, 1)


def stand(k, w=60, y=96, plate=None, col="metal4"):
    """Pedestal under the machine, sitting on the floor line (y = the Show's floor_y)."""
    k.rect(-w / 2, y - 7, w, 7, col, "ink"); k.rect(-w / 2 + 6, y - 20, 6, 13, col, "ink"); k.rect(w / 2 - 12, y - 20, 6, 13, col, "ink")
    k.rect(-w / 2 + 2, y - 23, w - 4, 4, "metal3", "ink"); k.shadow(0, y + 2, w * 0.9, 9, 0.5)
    if plate: k.rect(-w / 2 + 14, y - 16, w - 28, 8, "ink", plate)


def arrow(k, x0, y0, x1, y1, col="accent", head=4):
    a = math.atan2(y1 - y0, x1 - x0); k.line([(x0, y0), (x1, y1)], col, 1)
    k.poly([(x1, y1), (x1 - head * math.cos(a - 0.45), y1 - head * math.sin(a - 0.45)), (x1 - head * math.cos(a + 0.45), y1 - head * math.sin(a + 0.45))], col)


def bolts(k, pts, col="metal"):
    for x, y in pts: k.circle(x, y, 1.4, col, "ink", n=6)


# ------------------------------------------------------------------ electric parts
def magnet(k, x, y, w, h, pole="N", ang=0.0):
    """Permanent magnet block: N = red, S = blue (keep this in every film)."""
    k.box(x, y, w, h, "red" if pole == "N" else "water", "ink", ang)


def arc_magnet(k, r_out, r_in, a0, a1, pole="N"):
    """Curved stator magnet hugging a rotor (motor, generator, alternator)."""
    k.ring(0, 0, r_out, r_in, "red" if pole == "N" else "water", "ink", a0, a1)


def coil(k, x, y, w, h, turns=6, on=0.0, vertical=True, core="metal3"):
    """Wire coil around an iron core. on 0..1 = current flowing (copper brightens and glows)."""
    k.box(x, y, w * (0.5 if vertical else 1.25), h * (1.25 if vertical else 0.5), core, "ink")
    for i in range(turns):
        u = (i + 0.5) / turns
        if vertical: k.rect(x - w / 2, y - h / 2 + u * h - h / turns * 0.35, w, h / turns * 0.7, "fire" if on > 0.5 else "copper", None)
        else: k.rect(x - w / 2 + u * w - w / turns * 0.35, y - h / 2, w / turns * 0.7, h, "fire" if on > 0.5 else "copper", None)
    k.box(x, y, w, h, None, "ink")
    if on > 0.05: k.glow(x, y, max(w, h) * 1.3, "fire", 0.45 * on)


def armature(k, r=22, poles=3, ang=0.0, lit=None, body="metal2", winding="copper"):
    """DC-motor rotor: T-shaped iron poles with copper windings. lit = list of pole indices carrying current."""
    lit = lit or []
    for i in range(poles):
        a = ang + i * 360.0 / poles
        with k.at(0, 0, a):
            k.rect(r * 0.2, -r * 0.13, r * 0.62, r * 0.26, body, "ink")
            k.ring(0, 0, r, r * 0.8, body, "ink", -28, 28)
            on = i in lit
            for j in range(4): k.rect(r * 0.3 + j * r * 0.11, -r * 0.24, r * 0.07, r * 0.48, "fire" if on else winding, None)
            if on: k.glow(r * 0.5, 0, r * 0.6, "fire", 0.5)
    k.circle(0, 0, r * 0.24, "metal3", "ink"); k.circle(0, 0, r * 0.09, "metal", "ink")


def commutator(k, r=6, segs=3, ang=0.0, gap=14):
    """Split copper ring on the shaft; brushes rub on it (draw brushes with brush())."""
    for i in range(segs):
        a = ang + i * 360.0 / segs; k.ring(0, 0, r, r * 0.55, "copper", "ink", a - 180.0 / segs + gap / 2, a + 180.0 / segs - gap / 2)


def brush(k, x, y, w=6, h=4, spark=0.0, side=1):
    """Carbon brush + its spring; spark 0..1 flashes where it touches the commutator."""
    k.box(x, y, w, h, "metal4", "ink"); spring(k, x + side * w / 2, y, x + side * (w / 2 + 6), y, 3, 3, "metal")
    if spark > 0.1: k.glow(x - side * w / 2, y, 7, "white", spark); k.dot(x - side * w / 2, y, "white", 2)


def battery(k, x, y, w=16, h=9, name=None):
    k.box(x, y, w, h, "metal4", "ink"); k.rect(x - w / 2 + 1, y - h / 2 + 1, w * 0.45, h - 2, "red"); k.rect(x + w / 2, y - h * 0.2, 2, h * 0.4, "metal", "ink")
    if name: k.mark(f"{name}.plus", x - w / 2, y); k.mark(f"{name}.minus", x + w / 2 + 2, y)


def wire(k, pts, flow=None, col="copper", n=7, dots="accent"):
    """Wire along a polyline. flow = phase 0..1 to show current as travelling dots (None = no current)."""
    k.line(pts, col, 1)
    if flow is not None: k.stream(pts, n, flow, dots, 1)


def field(k, x0, x1, y, rows=5, h=30, phase=0.0, col="accent2"):
    """Magnetic field as rows of dashes drifting from N to S between two poles."""
    for i in range(rows):
        yy = y - h / 2 + (i + 0.5) * h / rows; k.stream([(x0, yy), (x1, yy)], 6, (phase + i * 0.17) % 1.0, col, 1)
