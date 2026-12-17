// ast-pixel-bits: 3D intro + outro around a 2D 8-bit film (Grow With AST). Built from our car-engine film (2026-12).
// Car + world from R24 (our own coded supercar). Engine: a coded inline-4 cutaway in the 2D film's colour code
// (cream cut faces, grey pistons, copper rods, gold crank, blue charge, orange fire), firing order 1-3-4-2.
// Rendered at 180 x 320 so one 3D pixel = 6 video pixels, the same grid as the 2D part.
// Every frame is a pure function of time t (hf-seek).
import * as THREE from "three";
import { RenderPixelatedPass } from "three/addons/postprocessing/RenderPixelatedPass.js";
import { EffectComposer, RenderPass, EffectPass, BloomEffect } from "postprocessing";

const BEAT = window.BEAT, B = (n) => n * BEAT, BT = (t) => t / BEAT, DUR = window.DUR, J1 = window.J1, J2 = window.J2;
const LOOP = window.MODE === "loop", MID = (J1 + J2) / 2;   // loop: the last frame is the first frame
// a wobble that repeats a whole number of times over the film in loop mode (so the seam is invisible)
const wob = (w, t) => (LOOP ? Math.sin(Math.max(1, Math.round(w * DUR / (2 * Math.PI))) * 2 * Math.PI * t / DUR) : Math.sin(w * t));
// LOOK (set in timeline.js as window.LOOK, else the current look): render size + colour depth of the 3D picture.
// mode 0 = full colour, 1 = levels per channel (+ Bayer dither), 2 = fixed palette (nearest colour, + dither), 3 = 4 green shades (Game Boy)
const LOOK = Object.assign({ w: 180, h: 320, mode: 0, levels: 256, dither: 0, palette: null, bloom: true }, window.LOOK || {});
const W = 1080, H = 1920, LW = LOOK.w, LH = LOOK.h;

// ---------- helpers ----------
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

// ---------- renderer ----------
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById("gl"), antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(LW, LH, false);
renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(); scene.fog = new THREE.Fog(0xc8628a, 40, 260);
const camera = new THREE.PerspectiveCamera(35, LW / LH, 0.02, 900);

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

// ---------- lights ----------
scene.add(new THREE.AmbientLight(0x9080c0, 1.15));
const key = new THREE.DirectionalLight(0xffc89a, 2.6); key.position.set(8, 6, 10); scene.add(key); shadowSetup(key, 9, 60);
const fill = new THREE.DirectionalLight(0xff7aa8, 1.6); fill.position.set(-6, 5, -8); scene.add(fill);
const sideKey = new THREE.DirectionalLight(0xffe0c0, 2.2); sideKey.position.set(14, 4, 3); scene.add(sideKey);

// ---------- sky, sun, world (from R24) ----------
const NAVY = new THREE.Color(0x161a3a);   // the 2D film's background (theme navy)
const skyMat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { uDark: { value: 0 } },
  vertexShader: `varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
  fragmentShader: `uniform float uDark; varying vec3 vP; void main(){ float y = vP.y;
    vec3 c = mix(vec3(1.0,0.83,0.48), vec3(1.0,0.54,0.3), smoothstep(0.0,0.05,y)); c = mix(c, vec3(0.85,0.34,0.48), smoothstep(0.05,0.16,y));
    c = mix(c, vec3(0.54,0.25,0.56), smoothstep(0.16,0.32,y)); c = mix(c, vec3(0.23,0.16,0.42), smoothstep(0.32,0.6,y)); if (y < 0.0) c = vec3(0.85,0.45,0.42);
    c = mix(c, vec3(0.086,0.102,0.227), uDark); gl_FragColor = vec4(pow(c, vec3(2.2)), 1.0); }` });
const sky = new THREE.Mesh(new THREE.SphereGeometry(500, 32, 16), skyMat);
sky.renderOrder = -10; scene.add(sky);
const sun = new THREE.Mesh(new THREE.PlaneGeometry(70, 70), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: false,
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
  fragmentShader: `varying vec2 vUv; void main(){ vec2 p = vUv - 0.5; if (length(p) > 0.5) discard; float y = vUv.y; if (y < 0.48 && fract(y*14.0) < (0.48 - y)*1.9) discard;
    vec3 c = mix(vec3(1.0,0.45,0.42), vec3(1.0,0.95,0.6), smoothstep(0.1,0.9,y)); gl_FragColor = vec4(pow(c, vec3(2.2)), 1.0); }` }));
sun.position.set(-140, 34, -300); sun.lookAt(0, 34, 0); sun.renderOrder = -9; scene.add(sun);   // behind the car: seen in the front 3/4 chase shot

const world = new THREE.Group(); scene.add(world);
world.add(at(new THREE.Mesh(new THREE.PlaneGeometry(900, 900).rotateX(-Math.PI / 2), toon(0xe0a070)), 0, -0.01, 0));
[-1, 1].forEach((s) => world.add(at(new THREE.Mesh(new THREE.PlaneGeometry(5, 900).rotateX(-Math.PI / 2), toon(0x4f8a3e)), s * 6.4, 0, 0)));
{ const r = new THREE.Mesh(new THREE.PlaneGeometry(7.6, 900).rotateX(-Math.PI / 2), toon(0x3b3552)); r.receiveShadow = true; world.add(r); }
[-1, 1].forEach((s) => world.add(at(new THREE.Mesh(new THREE.PlaneGeometry(0.18, 900).rotateX(-Math.PI / 2), toon(0xf2ead8)), s * 3.5, 0.01, 0)));
const NDASH = 44, dashes = new THREE.InstancedMesh(new THREE.BoxGeometry(0.2, 0.02, 2.2), toon(0xf5c518), NDASH); world.add(dashes);
const NPOLE = 22, poles = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.09, 0.11, 5.2, 6).translate(0, 2.6, 0), toon(0x6a4a3a), NPOLE); world.add(poles);
const NTREE = 46;
const trunks = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.18, 0.24, 1.4, 6).translate(0, 0.7, 0), toon(0x6a3e2e), NTREE);
const crowns = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1.2, 0), toon(0xffffff), NTREE);
world.add(trunks, crowns);
const TREECOL = [0x3f8a46, 0x58a84c, 0xe2733a, 0x2f6e4a];
for (let i = 0; i < NTREE; i++) crowns.setColorAt(i, col(TREECOL[i % 4]));
const cloudMat = toon(0xffd6e0);
for (let i = 0; i < 9; i++) {
  const g = new THREE.Group(); g.position.set(-260 + i * 55 + hash(i) * 30, 70 + hash(i + 2) * 40, -260 - hash(i + 4) * 80);
  for (let k = 0; k < 4; k++) { const s = new THREE.Mesh(new THREE.IcosahedronGeometry(9 + hash(i * 7 + k) * 7, 1), cloudMat); s.position.set(k * 11 - 16, hash(k + i) * 5, 0); s.scale.y = 0.55; g.add(s); }
  scene.add(g);
}
const dummy = new THREE.Object3D();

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
const envScene = new THREE.Scene();
envScene.add(new THREE.Mesh(new THREE.SphereGeometry(10, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide,
  vertexShader: `varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
  fragmentShader: `varying vec3 vP; void main(){ float y = vP.y; vec3 c = mix(vec3(1.0,0.7,0.4), vec3(0.95,0.4,0.5), smoothstep(0.0,0.2,y)); c = mix(c, vec3(0.3,0.2,0.5), smoothstep(0.2,0.8,y)); if (y < 0.0) c = mix(vec3(0.5,0.3,0.3), vec3(0.12,0.1,0.16), smoothstep(0.0,-0.3,y));
    c += vec3(1.6,1.2,0.8) * pow(max(dot(vP, normalize(vec3(-1.0,0.12,-0.15))),0.0), 60.0); gl_FragColor = vec4(c,1.0); }` })));
const envTex = new THREE.PMREMGenerator(renderer).fromScene(envScene, 0.02).texture;
const bodyMat = new THREE.MeshStandardMaterial({ vertexColors: true, metalness: 0.45, roughness: 0.26, envMap: envTex, envMapIntensity: 1.1, transparent: true });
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
const rimMat = new THREE.MeshStandardMaterial({ color: 0xb9bdc8, metalness: 0.95, roughness: 0.22, envMap: envTex, transparent: true });
const darkRim = new THREE.MeshStandardMaterial({ color: 0x2c2e36, metalness: 0.6, roughness: 0.4, transparent: true });
const wheels = [];
[[-1, FW], [1, FW], [-1, RW], [1, RW]].forEach(([s, z]) => {
  const g = new THREE.Group(); g.position.set(s * 0.84, WR, z);
  g.add(ol(cylX(WR, 0.27, tyreMat, 28), 1.03)); g.add(cylX(0.235, 0.29, darkRim, 28));
  for (let k = 0; k < 5; k++) { const sp = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.44, 0.07), rimMat); sp.rotation.x = k * Math.PI * 2 / 5; sp.position.x = s * 0.15; g.add(sp); }
  g.add(cylX(0.07, 0.3, rimMat, 12));
  g.traverse((o) => { if (o.isMesh) o.castShadow = true; });
  car.add(g); wheels.push(g);
});
// exhaust flames for FLOOR IT (bloom: colour above 1)
const flameMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(4.0, 1.7, 0.4) });
const flames = [-0.28, -0.12, 0.12, 0.28].map((x) => { const f = at(new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.4, 6).rotateX(-Math.PI / 2), flameMat), x, 0.34, -2.6); f.visible = false; car.add(f); return f; });
const XRAY = [bodyMat, winMat, carOL, stripeMat, lampMat, tailMat, tyreMat, rimMat, darkRim];
function carXray(a, gone = 0) {   // gone: 0..1, the whole car body fades out (only the engine on navy is left, like the 2D)
  XRAY.forEach((m) => { m.opacity = (1 - 0.9 * a) * (1 - gone); m.depthWrite = a < 0.5; });
  glassBody.visible = a > 0.01 && gone < 0.99; glassBody.material.uniforms.uA.value = a * (1 - gone);
  [body, win].forEach((o) => { o.visible = gone < 0.99; }); wheels.forEach((w) => { w.visible = gone < 0.99; });
}

// ---------- the engine: inline-4 cutaway behind the seats, same colour code as the 2D film ----------
const EZ = -1.25, CRY = 0.40, CR = 0.05, ROD = 0.17, BORE = 0.15, PH = 0.08;       // crank height, crank radius, rod, bore, piston height (car units)
const XS = [-0.36, -0.12, 0.12, 0.36], PHASE = [0, 180, 180, 0], FIRE = [0.0, 1.5, 0.5, 1.0];   // order 1-3-4-2, cylinder 1 on screen-left from the front
const ROOF = CRY + CR + ROD + PH + 0.012;
const eng = new THREE.Group(); eng.position.set(0, 0, EZ); car.add(eng);
const cream = toon(0xe8dcb4), metal = toon(0x8f93b8), copper = toon(0xd98a4a), gold = toon(0xf0c040), head = toon(0x2b2e4d), ink = toon(0x0a0b1c), white = toon(0xf4f4ff);
eng.add(ol(boxAt(-0.5, 0.5, CRY - 0.14, ROOF, -0.13, -0.1, ink), 1.01));                         // dark back of the bore
[-0.48, -0.24, 0, 0.24, 0.48].forEach((x) => eng.add(ol(boxAt(x - 0.012, x + 0.012, CRY + 0.08, ROOF, -0.12, 0.08, cream), 1.04)));   // cut walls
eng.add(ol(boxAt(-0.52, 0.52, ROOF, ROOF + 0.09, -0.12, 0.09, head), 1.02));                    // cylinder head
eng.add(ol(boxAt(-0.52, 0.52, CRY - 0.16, CRY - 0.11, -0.12, 0.09, metal), 1.02));            // sump rail
eng.add(ol(boxAt(-0.5, 0.5, CRY - 0.24, CRY - 0.16, -0.1, 0.07, toon(0x474b70)), 1.02));      // sump
eng.add(cylX(0.022, 1.06, gold, 10).translateY(CRY));                                          // main shaft
const cyl = XS.map((x, i) => {
  const g = new THREE.Group(); g.position.x = x; eng.add(g);
  const piston = ol(new THREE.Mesh(new THREE.CylinderGeometry(BORE / 2 - 0.005, BORE / 2 - 0.005, PH, 16), metal), 1.04); g.add(piston);
  piston.add(at(new THREE.Mesh(new THREE.CylinderGeometry(BORE / 2 - 0.003, BORE / 2 - 0.003, 0.008, 16), toon(0x474b70)), 0, PH * 0.2, 0));
  const rod = ol(new THREE.Mesh(new THREE.BoxGeometry(0.03, ROD, 0.025), copper), 1.06); g.add(rod);
  const web = ol(new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.15, 0.09), gold), 1.05); g.add(web);
  const gasMat = new THREE.MeshBasicMaterial({ color: 0x6fd0ff });
  const gas = new THREE.Mesh(new THREE.BoxGeometry(BORE - 0.02, 1, 0.02), gasMat); gas.position.z = -0.09; g.add(gas);
  const fireMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(5.0, 2.6, 0.7) });
  const fire = new THREE.Mesh(new THREE.SphereGeometry(0.045, 10, 8), fireMat); fire.position.y = ROOF - 0.03; g.add(fire);
  g.add(at(new THREE.Mesh(new THREE.BoxGeometry(0.018, 0.08, 0.018), white), 0, ROOF + 0.11, 0.0));                    // spark plug
  [-1, 1].forEach((s) => g.add(at(new THREE.Mesh(new THREE.BoxGeometry(0.008, 0.08, 0.008), metal), s * 0.035, ROOF + 0.04, 0)));   // valve stems
  return { piston, rod, web, gas, gasMat, fire, fireMat, i };
});
eng.traverse((o) => { if (o.isMesh) o.castShadow = false; });
// LOOK.flatEngine: draw the inside part like the 2D film draws it: flat colours, no warm sunset light on it
// (the 2D's crank is grey, not gold; its block is blue)
if (LOOK.flatEngine) { const FLAT = new Map([[0xf0c040, 0x6b6f96], [0x2b2e4d, 0x3d55c8]]);
  eng.traverse((o) => { if (o.isMesh && o.material && o.material.isMeshToonMaterial) { const h = o.material.color.getHex();
    o.material = new THREE.MeshBasicMaterial({ color: FLAT.get(h) ?? h }); } }); }
const GASCOL = { power: [new THREE.Color(1.0, 0.6, 0.17), new THREE.Color(0.89, 0.27, 0.17)], exhaust: new THREE.Color(0.48, 0.5, 0.6), intake: new THREE.Color(0.44, 0.82, 1.0), comp: new THREE.Color(0.85, 0.96, 1.0) };
function posePiston(c, crankDeg, cycle, rps) {
  const th = (crankDeg + PHASE[c.i]) * DEG, px = CR * Math.sin(th), py = CRY + CR * Math.cos(th);
  const d = CR * Math.cos(th) + Math.sqrt(ROD * ROD - (CR * Math.sin(th)) ** 2);            // crank centre -> wrist pin
  const wy = CRY + d; c.piston.position.set(0, wy + PH * 0.3, 0);
  c.rod.position.set(px / 2, (py + wy) / 2, 0.02); c.rod.rotation.z = Math.atan2(px, wy - py);
  c.web.position.set(0, CRY + CR * 0.35 * Math.cos(th), 0.035); c.web.rotation.z = -th;
  const crown = wy + PH * 0.8, h = Math.max(0.004, ROOF - crown);
  c.gas.scale.y = h; c.gas.position.y = crown + h / 2;
  const cy = mod(cycle, 2);
  if (rps > 12) { c.gasMat.color.setRGB(1.0, 0.55 + 0.1 * hash(c.i + Math.floor(cycle * 7)), 0.2); c.fire.visible = true; c.fireMat.color.setRGB(2.4, 1.2, 0.35); return; }   // real speed: the bangs merge into one glow
  if (cy < 0.5) c.gasMat.color.copy(GASCOL.power[0]).lerp(GASCOL.power[1], cy / 0.5);
  else if (cy < 1.0) c.gasMat.color.copy(GASCOL.exhaust);
  else if (cy < 1.5) c.gasMat.color.copy(GASCOL.intake);
  else c.gasMat.color.copy(GASCOL.comp);
  c.fire.visible = cy < 0.16; c.fireMat.color.setRGB(5.0, 2.6, 0.7);
}

// ---------- speed: revolutions per second over time (integrated, so every frame is exact) ----------
const RPS_SLOW = 2 / (8 * BEAT);                            // = the 2D film's base slow motion: one 1-3-4-2 cycle per bar
function rpsAt(bt) {
  if (bt < 11.5) return 100;                                // 6,000 rpm
  if (bt < 15.5) return Math.exp(lerp(Math.log(100), Math.log(RPS_SLOW), easeOut((bt - 11.5) / 4)));   // SLOWING...
  if (bt < J2) return RPS_SLOW;
  if (bt < J2 + 5.5) return 13.33;                          // 800 rpm: the 2D REAL SPEED carried into 3D
  if (LOOP) return lerp(13.33, 100, ss(J2 + 5.5, J2 + 9.5, bt));   // loop: back up to the opening 6,000 rpm
  if (bt < J2 + 10) return lerp(13.33, 50, ss(J2 + 5.5, J2 + 7, bt));    // 3,000 rpm cruising
  return lerp(50, 108, ss(J2 + 10, J2 + 11.5, bt));         // FLOOR IT, 6,500 rpm
}
const roadAt = (bt) => (bt < 11.5 ? 30 : bt < J2 ? 30 * rpsAt(bt) / 100 : bt < J2 + 10 || LOOP ? lerp(18, 30, ss(J2 + 5.5, J2 + 8, bt)) : 30);
const STEP = 1 / 240, NT = Math.ceil(DUR / STEP) + 2, REV = new Float64Array(NT), DIST = new Float64Array(NT);
for (let i = 1; i < NT; i++) { const bt = BT((i - 0.5) * STEP); REV[i] = REV[i - 1] + rpsAt(bt) * STEP; DIST[i] = DIST[i - 1] + roadAt(bt) * STEP; }
const table = (T, t) => { const x = clamp(t / STEP, 0, NT - 1.001), i = Math.floor(x); return lerp(T[i], T[i + 1], x - i); };
const REV0 = table(REV, B(J1));                             // cylinder 1 fires exactly on the 3D -> 2D join, as the 2D clip opens on its bang
// loop: the road moves a whole number of 240 m tiles (dashes, poles, trees all repeat every 240 m) and the wheels
// turn a whole number of times, so the last frame is the first frame
const TILE = 240, DTOT = table(DIST, DUR), DSCALE = LOOP ? Math.max(1, Math.round(DTOT / TILE)) * TILE / DTOT : 1;
const revAt = (t) => table(REV, t) - REV0, distAt = (t) => table(DIST, t) * DSCALE;
// FLOOR IT: the car pulls away from the camera car and leaves the frame
const exitAt = (bt) => { if (LOOP) return 0; const u = Math.max(0, bt - (J2 + 10.5)) * BEAT; return 9.0 * u * u; };

// ---------- camera: keys [beat, pos, target, fov, "orbit"?] ----------
const CHASE = [V3(5.0, 1.7, 8.2), V3(0, 0.75, 0.2), 36];
const NEAR = [V3(1.5, 1.25, 1.2), V3(0, 0.6, -1.25), 52];
const ENG = [V3(0, 0.62, 0.62), V3(0, 0.6, EZ), 58];
// measured against the 2D frames: the 2D engine is 1.156x wider at chapter zoom 1.55 and sits 8/960 lower
const engAt = (zoom) => [V3(0, 0.635, 0.62), V3(0, 0.615, EZ), 2 * Math.atan(Math.tan(29 * DEG) / (1.156 * zoom / 1.55)) / DEG];
const ENG_HOOK = engAt(1.45), ENG_CH1 = engAt(1.55), ENG_REAL = engAt(1.5);
const REAR = [V3(-4.6, 2.0, -7.6), V3(0, 0.8, 0.0), 38];
const CAM = [
  [0, ...CHASE], [7.0, ...CHASE],
  [8.6, ...NEAR], [10.6, ...ENG], [13.5, ...ENG], [J1 - 0.75, ...ENG_HOOK], [J1 + 0.6, ...ENG_CH1], [J1 + 1, ...ENG_CH1],
  [J2 - 2, ...ENG_REAL], [J2 + 0.6, ...ENG_REAL], [J2 + 3, ...ENG],
  [J2 + 5.2, ...REAR], [J2 + 7, ...REAR],
  [J2 + 9, ...CHASE, "orbit"], [DUR / BEAT, ...CHASE],   // ends on CAM[0]: loop mode needs that
];
function camAt(bt) {
  let i = 0; while (i < CAM.length - 2 && CAM[i + 1][0] <= bt) i++;
  const a = CAM[i], c = CAM[i + 1], u = clamp((bt - a[0]) / (c[0] - a[0])), k = c[4] === "orbit" ? easeIO(u) : easeIO(u);
  const tgt = a[2].clone().lerp(c[2], k);
  if (c[4] === "orbit") {
    const ra = a[1].clone().sub(a[2]), rc = c[1].clone().sub(c[2]);
    const r = lerp(Math.hypot(ra.x, ra.z), Math.hypot(rc.x, rc.z), k), az0 = Math.atan2(ra.x, ra.z), az1 = Math.atan2(rc.x, rc.z);
    const az = az0 + Math.atan2(Math.sin(az1 - az0), Math.cos(az1 - az0)) * k;
    return { pos: V3(tgt.x + Math.sin(az) * r, tgt.y + lerp(ra.y, rc.y, k), tgt.z + Math.cos(az) * r), tgt, fov: lerp(a[3], c[3], k) };
  }
  return { pos: a[1].clone().lerp(c[1], k), tgt, fov: lerp(a[3], c[3], k) };
}
function snapToPixelGrid(cam, tgt) {
  cam.updateMatrixWorld(); const d = cam.position.distanceTo(tgt), p = 2 * d * Math.tan(cam.fov * DEG / 2) / LH;
  const e = cam.matrixWorld.elements, right = V3(e[0], e[1], e[2]).normalize(), up = V3(e[4], e[5], e[6]).normalize();
  const pr = cam.position.dot(right), pu = cam.position.dot(up);
  cam.position.addScaledVector(right, Math.round(pr / p) * p - pr).addScaledVector(up, Math.round(pu / p) * p - pu); cam.updateMatrixWorld();
}
const darkAt = (bt) => Math.max(LOOK.dusk || 0, darkRaw(bt));
const darkRaw = (bt) => (bt < MID ? ss(12.5, 15.2, bt) : 1 - ss(J2 + 0.6, J2 + 3, bt));
const FOGC = new THREE.Color(0xc8628a);
// every road / ground / tree / cloud colour also fades to the navy, so only the engine is left (like the 2D film)
const WORLDMATS = []; [world, ...scene.children.filter((o) => o.isGroup && o !== world && o !== car)].forEach((g) => g.traverse((o) => {
  if (o.isMesh && o.material && o.material.color && !WORLDMATS.some((w) => w.m === o.material)) WORLDMATS.push({ m: o.material, c: o.material.color.clone() }); }));
const fadeWorld = (k) => WORLDMATS.forEach(({ m, c }) => m.color.copy(c).lerp(NAVY, k));
const xrayAt = (bt) => (bt < MID ? ss(5.6, 7.2, bt) : 1 - ss(J2 + 4.4, J2 + 6.4, bt));

// ---------- post: pixel pass -> sRGB -> bloom ----------
const rtMain = new THREE.WebGLRenderTarget(LW, LH, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
const pxPass = new RenderPixelatedPass(1, scene, camera, LOOK.edges === false ? { normalEdgeStrength: 0, depthEdgeStrength: 0 } : { normalEdgeStrength: 0.5, depthEdgeStrength: 0.7 }); pxPass.setSize(LW, LH);
const postScene = new THREE.Scene(), postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const PAL = (LOOK.palette || ["#000000"]).map((h) => { const n = parseInt(h.slice(1), 16); return new THREE.Vector3((n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255); });   // display (sRGB) values
while (PAL.length < 64) PAL.push(PAL[PAL.length - 1]);
const postMat = new THREE.ShaderMaterial({ uniforms: { tMain: { value: rtMain.texture }, uFlash: { value: 0 }, uMode: { value: LOOK.mode }, uLevels: { value: LOOK.levels }, uDither: { value: LOOK.dither }, uPal: { value: PAL }, uNPal: { value: (LOOK.palette || [1]).length } },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
  fragmentShader: `uniform sampler2D tMain; uniform float uFlash; uniform int uMode; uniform float uLevels; uniform float uDither; uniform vec3 uPal[64]; uniform int uNPal; varying vec2 vUv;
    float bayer(vec2 p){ int x = int(mod(p.x, 4.0)), y = int(mod(p.y, 4.0)); int i = x + y * 4;
      int m[16] = int[16](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5); return (float(m[i]) + 0.5) / 16.0 - 0.5; }
    vec3 toSRGB(vec3 c){ c = max(c, 0.0); return mix(c*12.92, 1.055*pow(c, vec3(1.0/2.4)) - 0.055, step(0.0031308, c)); }
    void main(){ vec3 c = toSRGB(texture2D(tMain, vUv).rgb); c = mix(c, vec3(1.0,0.97,0.9), uFlash);
      float d = bayer(gl_FragCoord.xy) * uDither;
      if (uMode == 1) { float L = uLevels - 1.0; c = clamp(floor(c * L + 0.5 + d) / L, 0.0, 1.0); }
      else if (uMode == 2) { vec3 q = clamp(c + d * 0.18, 0.0, 1.0); float best = 1e9; vec3 bc = q;
        for (int i = 0; i < 64; i++) { if (i >= uNPal) break; vec3 e = q - uPal[i]; float k = dot(e * vec3(0.3, 0.59, 0.11), e); if (k < best) { best = k; bc = uPal[i]; } } c = bc; }
      else if (uMode == 4) {   // the 2D film's own model: flat palette colour x 4 halftone light steps (+ its vignette)
        vec3 Wl = vec3(0.3, 0.59, 0.11); float l = max(dot(c, Wl), 1e-3); vec3 cn = c / l; float best = 1e9; vec3 bc = c; float bl = 1.0;
        for (int i = 0; i < 64; i++) { if (i >= uNPal) break; float pl = max(dot(uPal[i], Wl), 1e-3); vec3 e = cn - uPal[i] / pl; float g = log(l / pl);
          float k = dot(e, e) + 0.35 * g * g; if (k < best) { best = k; bc = uPal[i]; bl = pl; } }
        vec2 q = vUv - 0.5; float vig = 1.0 - 0.42 * clamp((length(vec2(q.x / 0.75, q.y / 0.62)) - 0.55) / 0.6, 0.0, 1.0);
        float lv = clamp(floor(clamp(l / bl * vig, 0.0, 1.25) * 4.0 + bayer(gl_FragCoord.xy) * uDither + 0.5) / 4.0, 0.25, 1.25);
        c = clamp(bc * lv, 0.0, 1.0); }
      else if (uMode == 3) { float l = dot(c, vec3(0.3, 0.59, 0.11)); int s = int(clamp(floor(l * 4.0 + d), 0.0, 3.0));
        c = s == 0 ? vec3(0.06,0.22,0.06) : s == 1 ? vec3(0.19,0.38,0.19) : s == 2 ? vec3(0.55,0.67,0.06) : vec3(0.61,0.74,0.06); }
      gl_FragColor = vec4(c, 1.0); }` });
postScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), postMat));
const composer = new EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType });
composer.addPass(new RenderPass(postScene, postCam));
if (LOOK.bloom) composer.addPass(new EffectPass(postCam, new BloomEffect({ luminanceThreshold: 0.9, luminanceSmoothing: 0.12, intensity: 0.8, mipmapBlur: true, radius: 0.55 })));
composer.setSize(LW, LH, false);

// ---------- pixel dissolve between the 3D layer and the 2D clip: 4x4 Bayer dither in 6 px cells ----------
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const MASKS = [];
for (let n = 0; n <= 16; n++) {
  const c = document.createElement("canvas"); c.width = c.height = 24; const g = c.getContext("2d"); g.fillStyle = "#000";
  for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) if (BAYER[j * 4 + i] < n) g.fillRect(i * 6, j * 6, 6, 6);
  MASKS.push(`url(${c.toDataURL()})`);
}
const layer = document.getElementById("three");
function setDissolve(k) {   // k = share of the 3D layer shown, 0..1
  const n = Math.round(clamp(k) * 16);
  if (n >= 16) { layer.style.opacity = "1"; layer.style.webkitMaskImage = layer.style.maskImage = "none"; return true; }
  if (n <= 0) { layer.style.opacity = "0"; return false; }   // opacity, not visibility: the timed canvases set their own visibility
  layer.style.opacity = "1"; layer.style.webkitMaskImage = layer.style.maskImage = MASKS[n];
  layer.style.webkitMaskSize = layer.style.maskSize = "24px 24px"; layer.style.webkitMaskRepeat = layer.style.maskRepeat = "repeat";
  return true;
}
// slow merges: 1.5 beats each. Into 2D: centred on the join (the 2D casing is still fading open, like our glass body);
// back to 3D: the 1.5 beats before the 2D clip ends (its REAL SPEED chapter).
const showAt = (bt) => (bt < J1 - 0.75 ? 1 : bt < J1 + 0.75 ? 1 - ss(J1 - 0.75, J1 + 0.75, bt) : bt < J2 - 1.5 ? 0 : bt < J2 ? ss(J2 - 1.5, J2, bt) : 1);

// ---------- 2D overlay: speed chip + engine label (same look as the 2D film) ----------
const ui = document.getElementById("ui"), cx = ui.getContext("2d");
const FONT = (n) => `${n}px PS2P`;
function chip(txt, red, blink) {
  const w = txt.length * 24 + 64; cx.fillStyle = "#0a0b1c"; cx.fillRect(40, 116, w, 56);
  cx.strokeStyle = red ? "#ff5a3c" : "#3ce8f0"; cx.lineWidth = 4; cx.strokeRect(42, 118, w - 4, 52);
  cx.fillStyle = red ? "#ff5a3c" : "#3ce8f0"; cx.font = FONT(24); cx.textBaseline = "middle"; cx.textAlign = "left";
  if (!blink) cx.fillText((red ? "▶" : "II") + txt, 56, 146);
}
const project = (v) => { const p = v.clone().project(camera); return { x: (p.x + 1) / 2 * W, y: (1 - p.y) / 2 * H }; };
function label(txt, ax, ay, tx, ty, a) {
  if (a < 0) return; const k = clamp(a / 0.15), w = txt.length * 24 + 36;
  cx.strokeStyle = "#f4f4ff"; cx.lineWidth = 4; cx.beginPath(); cx.moveTo(ax, ay); cx.lineTo(lerp(ax, tx, k), lerp(ay, ty, k)); cx.stroke();
  if (k >= 1) { const n = Math.ceil(txt.length * clamp((a - 0.15) / 0.2)); cx.fillStyle = "#0a0b1c"; cx.fillRect(tx, ty - 26, w, 52); cx.strokeStyle = "#ffd23c"; cx.strokeRect(tx + 2, ty - 24, w - 4, 48);
    cx.fillStyle = "#ffd23c"; cx.font = FONT(24); cx.textBaseline = "middle"; cx.textAlign = "left"; cx.fillText(txt.slice(0, n), tx + 18, ty + 2); }
}

// ---------- frame ----------
function renderAt(t) {
  t = clamp(t, 0, DUR); const bt = BT(t);
  cx.clearRect(0, 0, W, H);
  if (!setDissolve(showAt(bt))) return;                    // the 2D clip is on: nothing to draw
  renderer.autoClear = true;
  const dist = distAt(t), rev = revAt(t), rps = rpsAt(bt), ex = exitAt(bt);

  for (let i = 0; i < NDASH; i++) { dummy.position.set(0, 0.02, mod(i * 6 - dist, 240) - 120); dummy.rotation.set(0, 0, 0); dummy.scale.set(1, 1, 1); dummy.updateMatrix(); dashes.setMatrixAt(i, dummy.matrix); }
  for (let i = 0; i < NPOLE; i++) { dummy.position.set(i % 2 ? 7.2 : -7.2, 0, mod(i * 11 - dist, 240) - 120); dummy.updateMatrix(); poles.setMatrixAt(i, dummy.matrix); }
  for (let i = 0; i < NTREE; i++) {
    const side = i % 2 ? 1 : -1, z = LOOP ? mod(i * 5.2 + hash(i) * 5 - dist, TILE) - TILE / 2 : mod(i * 7.3 + hash(i) * 5 - dist, 300) - 150, s = 0.8 + hash(i + 9) * 0.7;
    dummy.position.set(side * (9.5 + hash(i + 3) * 14), 0, z); dummy.scale.set(s, s, s); dummy.updateMatrix(); trunks.setMatrixAt(i, dummy.matrix);
    dummy.position.y = 1.4 * s + 0.6 * s; dummy.updateMatrix(); crowns.setMatrixAt(i, dummy.matrix); dummy.position.y = 0;
  }
  dummy.scale.set(1, 1, 1);
  dashes.instanceMatrix.needsUpdate = poles.instanceMatrix.needsUpdate = trunks.instanceMatrix.needsUpdate = crowns.instanceMatrix.needsUpdate = true;

  car.position.set(0, 0.01 * wob(23, t) * clamp(rps / 50), ex);
  const wturn = LOOP ? (2 * Math.PI * Math.round(distAt(DUR) / WR / (2 * Math.PI)) - distAt(DUR) / WR) * t / DUR : 0;
  wheels.forEach((w) => { w.rotation.x = (dist + ex) / WR + wturn; });
  const dk = darkAt(bt); skyMat.uniforms.uDark.value = dk;
  carXray(xrayAt(bt), darkRaw(bt)); fadeWorld(dk);
  scene.fog.color.copy(FOGC).lerp(NAVY, dk); scene.fog.near = lerp(40, 2.25, dk); scene.fog.far = lerp(260, 4.2, dk);
  const fl = !LOOP && bt > J2 + 10.2 && bt < J2 + 14; flames.forEach((f, i) => { f.visible = fl && hash(Math.floor(t * 30) + i) > 0.25; f.scale.set(1, 1, 0.7 + hash(Math.floor(t * 30) * 3 + i) * 0.8); });

  // engine (only drawn while the body is glass)
  eng.visible = xrayAt(bt) > 0.02;
  if (eng.visible) cyl.forEach((c) => posePiston(c, rev * 360, rev - FIRE[c.i], rps));

  const cc = camAt(bt);
  camera.position.copy(cc.pos); camera.fov = cc.fov * (1 + 0.012 * wob(1.15, t)); camera.updateProjectionMatrix(); camera.lookAt(cc.tgt);
  snapToPixelGrid(camera, cc.tgt);

  pxPass.render(renderer, rtMain);
  postMat.uniforms.uFlash.value = LOOP ? 0 : 0.55 * Math.max(0, 1 - Math.abs(bt - (J2 + 10.2)) / 0.25) * (bt > J2 + 9.9 ? 1 : 0);   // flash on FLOOR IT
  renderer.setRenderTarget(null); renderer.autoClear = false; composer.render(0); renderer.autoClear = true;

  cx.imageSmoothingEnabled = false;
  if (bt < 11.5) chip("REAL SPEED", true, false);
  else if (bt < J1 + 1) chip("SLOWING...", false, Math.floor(t * 4) % 2 === 1);
  else if (bt >= J2 - 1) chip("REAL SPEED", true, false);
  if (bt > 9.2 && bt < 14.5) { const p = project(V3(XS[0], CRY + 0.05, EZ + 0.08)); label(window.PART_LABEL || "4-CYLINDER ENGINE", p.x, p.y, 120, 1460, t - B(9.2)); }
}

window.__hf = window.__hf || {};
window.__hf.buildReady = window.__hf.buildReady || {};
window.__hf.buildReady["scene"] = document.fonts.load("22px PS2P").then(() => {
  window.addEventListener("hf-seek", (e) => renderAt(e.detail.time));
  window.__render = renderAt;
  renderAt(0);
});
