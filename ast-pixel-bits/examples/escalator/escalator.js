// escalator.js - one coded escalator for both ast-pixel-bits styles (own design).
// Built in the 2D film's units (x right, y DOWN in 2D -> Y up here, so Y = -y), then scaled by U into metres.
// Same numbers as twod/film.py, so the 3D and the 2D line up at the joins.
// escalator(T, mat) -> { root, update(shift, opt), tags, panelMats, setXray(a), U }
//   shift = chain travel in 2D units (one step pitch = 13 per step); opt = { hidden: 0..1, tracks: 0..1 }
export function escalator(T, mat, o = {}) {
  const U = o.U ?? 1 / 25, FLOOR = 44, TOPF = -18, SLOPE = Math.PI / 6, PITCH = 13, RS = 10, W = 28;
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, k) => a + (b - a) * k;
  // ---------- the closed step-chain path (identical to film.py) ----------
  const ybT = FLOOR - 8, ytT = TOPF - 8, run = (ybT - ytT) / Math.tan(SLOPE);
  const SX0 = -run / 2, SX1 = run / 2, xb = SX0 - 14, xt = SX1 + 14;
  const cyT = ytT + RS, cyB = ybT + RS, loT = ytT + 2 * RS, loB = ybT + 2 * RS;
  let pts = [[xb, ybT], [SX0, ybT], [SX1, ytT], [xt, ytT]];
  for (let i = 1; i < 10; i++) { const a = i * Math.PI / 10; pts.push([xt + RS * Math.sin(a), cyT - RS * Math.cos(a)]); }
  pts.push([xt, loT], [SX1 + 6, loT], [SX0 + 6, loB], [xb, loB]);
  for (let i = 1; i < 10; i++) { const a = i * Math.PI / 10; pts.push([xb - RS * Math.sin(a), cyB + RS * Math.cos(a)]); }
  for (let r = 0; r < 2; r++) { const q = []; for (let i = 0; i < pts.length; i++) { const a = pts[i], b = pts[(i + 1) % pts.length];
    q.push([0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]], [0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]]); } pts = q; }
  const cum = [0]; for (let i = 0; i < pts.length; i++) { const a = pts[i], b = pts[(i + 1) % pts.length]; cum.push(cum[i] + Math.hypot(b[0] - a[0], b[1] - a[1])); }
  const LEN = cum[pts.length], NSTEP = Math.round(LEN / PITCH);
  function atD(d) {
    d = ((d % LEN) + LEN) % LEN; let lo = 0, hi = pts.length;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (cum[m] <= d) lo = m; else hi = m; }
    const a = pts[lo], b = pts[(lo + 1) % pts.length], u = (d - cum[lo]) / Math.max(1e-6, cum[lo + 1] - cum[lo]);
    return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, Math.atan2(b[1] - a[1], b[0] - a[0])];
  }
  const rise = (x) => PITCH * Math.tan(SLOPE) * clamp(Math.min((x - SX0) / 14, (SX1 - x) / 14) + 0.5);
  const upperY = (x) => lerp(FLOOR - 8, TOPF - 8, clamp((x - SX0) / (SX1 - SX0)));
  const isUpper = (x, y) => x >= xb - 0.5 && x <= xt + 0.5 && y < upperY(x) + RS * 0.6;

  const root = new T.Group(); root.scale.setScalar(U);
  const put = (m, x, y, z = 0, par = root) => { m.position.set(x, y, z); par.add(m); return m; };
  const box = (c, w, h, d) => { const m = new T.Mesh(new T.BoxGeometry(w, h, d), typeof c === "number" ? mat(c) : c); m.castShadow = m.receiveShadow = true; return m; };
  const cylZ = (c, r, len, n = 16) => { const m = new T.Mesh(new T.CylinderGeometry(r, r, len, n).rotateX(Math.PI / 2), typeof c === "number" ? mat(c) : c); m.castShadow = true; return m; };
  const tmat = (c, op) => { const m = mat(c).clone(); m.transparent = true; m.opacity = op; m.depthWrite = op > 0.9; return m; };

  // ---------- floors, landings, comb plates ----------
  put(box(0x3c4566, 140, 40, 120), xb - 70 + 4, -(FLOOR + 20));                       // lower floor
  put(box(0x3c4566, 140, 8, 120), xt + 70 - 4, -(TOPF + 4));                          // upper floor
  put(box(0x2a3150, 140, 90, 120), xt + 74, -(TOPF + 8 + 45));                        // wall under the upper floor
  [[xb + 2, FLOOR], [xt - 2, TOPF]].forEach(([x, y]) => put(box(0xe8dcb4, 7, 1.2, W), x, -y + 0.6));   // comb plates
  // ---------- truss: far side panel (dark, always solid) and near side panel (body colour, turns x-ray) ----------
  const truss = [[xb - 16, FLOOR - 12], [SX0 - 4, FLOOR - 12], [SX1 - 4, TOPF - 12], [xt + 16, TOPF - 12],
                 [xt + 16, TOPF + 26], [SX1 + 8, TOPF + 26], [SX0 + 10, FLOOR + 26], [xb - 16, FLOOR + 26]];
  const shp = new T.Shape(truss.map(([x, y]) => new T.Vector2(x, -y)));
  const panelGeo = new T.ExtrudeGeometry(shp, { depth: 1.5, bevelEnabled: false });
  const far = new T.Mesh(panelGeo, mat(0x232a4a)); far.position.z = -W / 2 - 5.5; far.receiveShadow = true; root.add(far);
  const nearMat = tmat(0x3d55c8, 1), near = new T.Mesh(panelGeo, nearMat); near.position.z = W / 2 + 4; near.castShadow = true; root.add(near);
  const bottomMat = tmat(0x2f3f99, 1);                                                // underside of the truss
  // ---------- balustrades (glass) + black handrails ----------
  const up = pts.filter(([x, y]) => isUpper(x, y)).sort((a, b) => a[0] - b[0]);
  const hr = up.filter((_, i) => i % 2 === 0).map(([x, y]) => [x, -(y - 26)]);
  const glassMat = tmat(0x9fe8ff, 0.28), railMat = mat(0x14161f);
  [-1, 1].forEach((s) => {
    const z = s * (W / 2 + 1.5);
    const g = new T.Shape([...hr.map(([x, y]) => new T.Vector2(x, y - 1)), ...hr.slice().reverse().map(([x, y]) => new T.Vector2(x, y - 20))]);
    const gm = new T.Mesh(new T.ShapeGeometry(g), glassMat); gm.position.z = z; root.add(gm);
    const curve = new T.CatmullRomCurve3(hr.map(([x, y]) => new T.Vector3(x, y, z)));
    const tube = new T.Mesh(new T.TubeGeometry(curve, 80, 1.3, 6), railMat); tube.castShadow = true; root.add(tube);
  });
  // ---------- the two tracks on the upper run (chain-wheel track + trailer-wheel track) ----------
  const trackA = mat(0x8f93b8).clone(), trackB = mat(0x8f93b8).clone();
  const cA = new T.Color(0x3ce8f0), cB = new T.Color(0xffd23c), cM = new T.Color(0x8f93b8);
  [-1, 1].forEach((s) => {
    const z = s * (W / 2 + 0.2);
    const ca = new T.CatmullRomCurve3(up.map(([x, y]) => new T.Vector3(x, -(y + 3), z)));
    const cb = new T.CatmullRomCurve3(up.map(([x, y]) => new T.Vector3(x - PITCH + 3.5, -(y + 3) + rise(x - PITCH / 2) + 0.0, z)));
    root.add(new T.Mesh(new T.TubeGeometry(ca, 90, 0.7, 5), trackA)); root.add(new T.Mesh(new T.TubeGeometry(cb, 90, 0.7, 5), trackB));
  });
  // ---------- sprockets (both sides) + motor ----------
  const sprockets = [];
  [[xb, cyB], [xt, cyT]].forEach(([x, y]) => [-1, 1].forEach((s) => {
    const g = new T.Group(); put(g, x, -y, s * (W / 2 + 1.5));
    g.add(cylZ(0x6b6f96, RS - 1.2, 1.6, 20)); g.add(cylZ(0xc9ccd6, 2.2, 2.2, 12));
    for (let k = 0; k < 10; k++) { const t = box(0x8f93b8, 2.2, 2.6, 1.6); const a = k * Math.PI / 5; t.position.set(Math.cos(a) * (RS - 0.4), Math.sin(a) * (RS - 0.4), 0); t.rotation.z = a; g.add(t); }
    sprockets.push(g);
  }));
  root.add(put(cylZ(0xc9ccd6, 1.6, W + 6, 10), xt, -cyT)); root.add(put(cylZ(0xc9ccd6, 1.6, W + 6, 10), xb, -cyB));   // axles
  const motor = new T.Group(); put(motor, xt - 26, -(cyT + 8), 0);
  motor.add(box(0x2a3b94, 16, 11, 12)); const mp = cylZ(0xc9ccd6, 3, 3); mp.position.set(8, 0, W / 2 - 2); motor.add(mp);
  [[-1], [1]].forEach(([s]) => { const b = box(0x14161f, 26, 1, 1); b.position.set(21, s * 2.6, W / 2 - 2); b.rotation.z = Math.atan2(cyT - (cyT + 8), 26) * -1 * 0.6; motor.add(b); });
  // ---------- chain links (instanced, both sides) ----------
  const NL = Math.round(LEN / (PITCH / 2)), links = new T.InstancedMesh(new T.BoxGeometry(PITCH / 2 - 0.8, 1.6, 1.2), mat(0x4a4e6e), NL * 2);
  links.castShadow = true; root.add(links); const dm = new T.Object3D();
  // ---------- steps ----------
  const stepMat = mat(0x9aa0c0), edgeMat = mat(0xffd23c), wheelMat = mat(0x14161f), retMat = mat(0x9aa0c0).clone(), cRet = new T.Color(0xff8a3c), cStep = new T.Color(0x9aa0c0);
  const steps = [];
  for (let i = 0; i < NSTEP; i++) {
    const g = new T.Group(); root.add(g);
    const tread = box(stepMat, PITCH - 0.6, 1.2, W - 1); tread.position.set(-PITCH / 2 + 0.2, 4.4, 0); g.add(tread);
    for (let r = 0; r < 4; r++) { const c = box(0x6b6f96, PITCH - 1.4, 0.35, 0.8); c.position.set(-PITCH / 2 + 0.2, 5.1, -W / 2 + 3 + r * (W - 6) / 3); g.add(c); }   // cleats
    const edge = box(edgeMat, 1.2, 0.5, W - 1); edge.position.set(-PITCH + 1.1, 5.0, 0); g.add(edge);
    [-1, 1].forEach((s) => { const e = box(edgeMat, PITCH - 1, 0.5, 1); e.position.set(-PITCH / 2, 5.0, s * (W / 2 - 1)); g.add(e); });
    const riser = box(0x7a7fa4, 1.0, 1, W - 1); g.add(riser);
    const wA = [-1, 1].map((s) => { const w = cylZ(wheelMat, 1.4, 1.6, 10); w.position.set(-1.5, -3, s * (W / 2 + 0.2)); g.add(w); return w; });
    const wB = [-1, 1].map((s) => { const w = cylZ(wheelMat, 1.4, 1.6, 10); w.position.set(-PITCH + 2.2, 0, s * (W / 2 + 0.2)); g.add(w); return w; });
    steps.push({ g, tread, riser, wB });
  }
  // ---------- tag anchors ----------
  const anchor = (x, y, z = W / 2 + 4) => { const a = new T.Object3D(); put(a, x, y, z); return a; };
  const tags = { motor: motor, sprocket: sprockets[3], comb: anchor(xt - 2, -TOPF + 1, 0),
    chainTrack: anchor(SX0 + 20, -(upperY(SX0 + 20) + 3)), trailerTrack: anchor(SX0 + 16, -(upperY(SX0 + 16) + 3) + rise(SX0 + 10)),
    topStep: steps[0].g, retStep: steps[Math.floor(NSTEP * 0.62)].g, centre: anchor(0, -((FLOOR + TOPF) / 2), 0) };
  const panelMats = [nearMat];
  function setXray(a) { nearMat.opacity = 1 - 0.92 * a; nearMat.depthWrite = a < 0.5; near.visible = a < 0.99; }

  function update(shift, opt = {}) {
    retMat.color.copy(cStep).lerp(cRet, opt.hidden || 0);
    trackA.color.copy(cM).lerp(cA, opt.tracks || 0); trackB.color.copy(cM).lerp(cB, opt.tracks || 0);
    steps.forEach((st, i) => {
      const [x, y, ang] = atD(i * LEN / NSTEP + shift);
      st.g.position.set(x, -y, 0);
      if (isUpper(x, y)) {
        const r = rise(x - PITCH / 2);
        st.g.rotation.set(0, 0, 0);
        st.riser.scale.y = 3 + r; st.riser.position.set(-PITCH + 1, 3.8 - (3 + r) / 2, 0);
        st.wB.forEach((w) => w.position.y = 2 - r);
        st.tread.material = stepMat;
      } else {
        st.g.rotation.set(0, 0, -ang);
        st.riser.scale.y = 3; st.riser.position.set(-PITCH + 1, 3.8 - 1.5, 0);
        st.wB.forEach((w) => w.position.y = 2);
        st.tread.material = retMat;
      }
    });
    sprockets.forEach((g) => { g.rotation.z = -shift / RS; });
    for (let j = 0; j < NL; j++) {
      const [x, y, ang] = atD(j * LEN / NL + shift);
      [-1, 1].forEach((s, k) => { dm.position.set(x, -y - 3, s * (W / 2 + 1.5)); dm.rotation.set(0, 0, -ang); dm.updateMatrix(); links.setMatrixAt(j * 2 + k, dm.matrix); });
    }
    links.instanceMatrix.needsUpdate = true;
  }
  update(0);
  return { root, update, tags, setXray, panelMats, U, PITCH, LEN, NSTEP, W, dims: { FLOOR, TOPF, SX0, SX1, xb, xt, cyT, cyB } };
}
