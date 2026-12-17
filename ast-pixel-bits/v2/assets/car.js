import * as THREE from './three.module.js';
const clamp = (x, a = 0, c = 1) => Math.min(c, Math.max(a, x));
const lerp = (a, c, k) => a + (c - a) * k;
const ss = (a, c, x) => { const k = clamp((x - a) / (c - a)); return k * k * (3 - 2 * k); };
const easeIO = (k) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
const easeOut = (k) => 1 - Math.pow(1 - k, 3);
const hash = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
const fract = (x) => x - Math.floor(x);
const mod = (a, n) => ((a % n) + n) % n;
const DEG = Math.PI / 180;
const col = (hex) => new THREE.Color(hex);
const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
const grad = new THREE.DataTexture(new Uint8Array([70, 140, 205, 255]), 4, 1, THREE.RedFormat);
grad.minFilter = grad.magFilter = THREE.NearestFilter; grad.needsUpdate = true;
const toon = (color, extra = {}) => new THREE.MeshToonMaterial({ color, gradientMap: grad, ...extra });
const OUTLINE = new THREE.MeshBasicMaterial({ color: 0x070a18, side: THREE.BackSide });
function ol(mesh, s = 1.05, mat = OUTLINE) { const o = new THREE.Mesh(mesh.geometry, mat); o.scale.setScalar(s); mesh.add(o); return mesh; }
const at = (m, x, y, z) => { m.position.set(x, y, z); return m; };
const cylX = (r, len, mat, seg = 24) => new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, seg).rotateZ(Math.PI / 2), mat);
const cylZ = (r, len, mat, seg = 16) => new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, seg).rotateX(Math.PI / 2), mat);
const boxAt = (x0, x1, y0, y1, z0, z1, mat) => at(new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), mat), (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
const shadowSetup = (l, r, far) => { l.castShadow = true; l.shadow.mapSize.set(1024, 1024); const c = l.shadow.camera; c.left = -r; c.right = r; c.top = r; c.bottom = -r; c.near = 0.5; c.far = far; l.shadow.bias = -0.0006; l.shadow.normalBias = 0.03; };
function fresnelMat(base) {
  return new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uA: { value: 0 } },
    vertexShader: `varying vec3 vN; varying vec3 vV; void main(){ vec4 mv = modelViewMatrix*vec4(position,1.0); vN = normalize(normalMatrix*normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `uniform float uA; varying vec3 vN; varying vec3 vV; void main(){ float f = 1.0 - abs(dot(normalize(vN), normalize(vV))); f = floor(f*5.0)/5.0;
      gl_FragColor = vec4(mix(vec3(${base.join(",")}), vec3(1.0), f), (0.05 + pow(f,2.0)*0.7)*uA); gl_FragColor.rgb = pow(max(gl_FragColor.rgb,0.0), vec3(2.2)); }` });
}
export function makeCar(scene){
// ---------- the car (R24 supercar, own design, no badges), faces +z ----------
const car = new THREE.Group(); scene.add(car);
const pw = (v, e) => Math.sign(v) * Math.pow(Math.abs(v), e);
function plf(pts, z) { if (z >= pts[0][0]) return pts[0][1]; for (let i = 1; i < pts.length; i++) if (z >= pts[i][0]) { const [z0, y0] = pts[i - 1], [z1, y1] = pts[i]; const k = (z - z0) / (z1 - z0); return lerp(y0, y1, k * k * (3 - 2 * k)); } return pts[pts.length - 1][1]; }
const TOP = [[2.36, 0.36], [2.3, 0.5], [2.05, 0.64], [1.6, 0.74], [1.1, 0.8], [0.6, 0.86], [0.42, 0.9], [0.0, 1.13], [-0.3, 1.18], [-0.62, 1.16], [-1.0, 1.06], [-1.6, 0.99], [-2.05, 0.96], [-2.3, 0.9], [-2.38, 0.66]];
const FW = 1.45, RW = -1.38, WR = 0.33, ARCH = 0.385, BELT = 0.8, ZF = 2.38, ZR = -2.4;
function bottomAt(z) {
  let y = 0.15 + 0.16 * ss(1.9, 2.38, z) + 0.14 * ss(-2.0, -2.4, z);
  [FW, RW].forEach((zw) => { const d = z - zw; if (Math.abs(d) < ARCH) y = Math.max(y, WR + Math.sqrt(ARCH * ARCH - d * d) + 0.02); });
  return y;
}
const widthAt = (z) => { const u = (z - (ZF + ZR) / 2) / ((ZF - ZR) / 2); return 0.99 * Math.pow(Math.max(0, 1 - Math.pow(Math.abs(u), 7)), 0.42) * (1 - 0.1 * ss(1.0, 2.3, z)) * (1 + 0.04 * ss(-0.4, -1.4, z)); };
const NZ = 180, NR = 72, cPos = [], cCol = [], cIdx = [];
const PAINT = col(0xd81c12), GLASS = col(0x263047), TRIM = col(0x1a1a20), LOUVRE = col(0x2a2c38), SILL = col(0x24242c);
for (let i = 0; i <= NZ; i++) {
  const z = lerp(ZF, ZR, i / NZ), yt = plf(TOP, z), yb = Math.min(bottomAt(z), yt - 0.02), wb = widthAt(z);
  for (let j = 0; j < NR; j++) {
    const a = (j / NR) * Math.PI * 2, s = Math.sin(a), c = Math.cos(a);
    const y = yb + (yt - yb) * (0.5 + 0.5 * pw(s, 0.32));
    const g = y > BELT && yt > BELT + 0.05 ? (y - BELT) / (yt - BELT) : 0;
    const x = wb * pw(c, 0.34) * (1 - 0.36 * Math.pow(g, 1.15));
    cPos.push(x, y, z);
    let k = PAINT; const topSurf = y > yt - 0.035;
    if (y > BELT + 0.05 && z < 0.56 && z > -0.92 && !(topSurf && z < 0.08)) k = GLASS;
    if (topSurf && z < -0.98 && z > -1.78 && Math.abs(x) < 0.4) k = fract(z * 11) < 0.45 ? LOUVRE : GLASS;
    if (y < 0.235) k = SILL;
    if (z > 2.2 && y < 0.44) k = TRIM;
    if (z < -2.22 && y < 0.5) k = TRIM;
    cCol.push(k.r, k.g, k.b);
  }
}
for (let i = 0; i < NZ; i++) for (let j = 0; j < NR; j++) { const a = i * NR + j, b = i * NR + ((j + 1) % NR), c = a + NR, d = b + NR; cIdx.push(a, c, b, b, c, d); }
const bodyGeo = new THREE.BufferGeometry();
bodyGeo.setAttribute("position", new THREE.Float32BufferAttribute(cPos, 3)); bodyGeo.setAttribute("color", new THREE.Float32BufferAttribute(cCol, 3));
bodyGeo.setIndex(cIdx); bodyGeo.computeVertexNormals();
const envTex=null, bodyMat=toon(0xffffff,{vertexColors:true,transparent:true});
const winMat = new THREE.MeshStandardMaterial({ color: 0x15151b, metalness: 0.3, roughness: 0.5, envMap: envTex, transparent: true });
const carOL = new THREE.MeshBasicMaterial({ color: 0x070a18, side: THREE.BackSide, transparent: true });
const body = new THREE.Mesh(bodyGeo, bodyMat); body.castShadow = true; car.add(body);
const bodyOL = new THREE.Mesh(bodyGeo, carOL); bodyOL.scale.set(1.012, 1.008, 1.004); body.add(bodyOL);
const win = new THREE.Group(); car.add(win);
[-1, 1].forEach((s) => { const m = new THREE.Mesh(new THREE.SphereGeometry(0.09, 12, 8), bodyMat); m.scale.set(0.9, 0.6, 1.3); at(m, s * 0.93, 0.93, 0.4); win.add(m); });
win.add(at(new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.035, 0.22), winMat), 0, 0.975, -2.22));
const stripeMat = new THREE.MeshStandardMaterial({ color: 0xc9ccd6, metalness: 0.9, roughness: 0.25, envMap: envTex, transparent: true });
[-0.28, -0.12, 0.12, 0.28].forEach((x) => win.add(at(cylZ(0.05, 0.14, stripeMat, 14), x, 0.34, -2.36)));
const glassBody = new THREE.Mesh(bodyGeo, fresnelMat([1.0, 0.45, 0.4])); glassBody.renderOrder = 8; car.add(glassBody);
const lampMat = new THREE.MeshBasicMaterial({ color: 0xfff4d0, transparent: true }), tailMat = new THREE.MeshBasicMaterial({ color: 0xff2a1a, transparent: true });
[-1, 1].forEach((s) => {
  const h = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.045, 0.32), lampMat); h.rotation.set(-0.34, s * 0.5, 0); at(h, s * 0.66, 0.6, 2.1); win.add(h);
  [0.42, 0.68].forEach((x) => win.add(at(cylZ(0.065, 0.04, tailMat, 16), s * x, 0.76, -2.34)));
});
const tyreMat = new THREE.MeshStandardMaterial({ color: 0x18181c, roughness: 0.85, metalness: 0.0, transparent: true });
const rimMat = toon(0xcfdaf0,{transparent:true});
const darkRim = new THREE.MeshStandardMaterial({ color: 0x2c2e36, metalness: 0.6, roughness: 0.4, transparent: true });
const wheels = [];
[[-1, FW], [1, FW], [-1, RW], [1, RW]].forEach(([s, z]) => {
  const g = new THREE.Group(); g.position.set(s * 0.84, WR, z);
  g.add(cylX(WR, 0.27, tyreMat, 28)); g.add(cylX(0.235, 0.29, darkRim, 28));
  for (let k = 0; k < 5; k++) { const sp = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.44, 0.07), rimMat); sp.rotation.x = k * Math.PI * 2 / 5; sp.position.x = s * 0.16; g.add(sp); }
  g.add(cylX(0.07, 0.3, rimMat, 12));
  g.traverse((o) => { if (o.isMesh) o.castShadow = true; });
  car.add(g); wheels.push(g);
});
const XRAY = [bodyMat, winMat, carOL, stripeMat, lampMat, tailMat, tyreMat, rimMat, darkRim];
function carXray(a, gone = 0) {   // gone: 0..1, the whole car body fades out (only the engine on navy is left, like the 2D)
  XRAY.forEach((m) => { m.opacity = (1 - 0.9 * a) * (1 - gone); m.depthWrite = a < 0.5; });
  glassBody.visible = a > 0.01 && gone < 0.99; glassBody.material.uniforms.uA.value = a * (1 - gone);
  [body, win].forEach((o) => { o.visible = gone < 0.99; }); wheels.forEach((w) => { w.visible = gone < 0.99; });
}
return {car,wheels,carXray,WR};}
