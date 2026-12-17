// Escalator, 8-bit host: the station-hall world (pasted into the template scene.js after the escalator block). Needs: car, esc, U, toon, boxAt, escalator.
// ---------- the world for THIS topic: a station hall (no road). Built in the escalator's frame, in metres:
// x = up the escalator, z = across (the side panel faces +z, the camera side), y = up; the lower floor is y = 0.
const station = new THREE.Group(); scene.add(station); station.position.copy(car.position); station.rotation.copy(car.rotation);
const sBox = (c, x0, x1, y0, y1, z0, z1) => { const m = boxAt(x0, x1, y0, y1, z0, z1, toon(c)); m.castShadow = m.receiveShadow = true; station.add(m); return m; };
const UPY = (esc.dims.FLOOR - esc.dims.TOPF) * U;            // upper floor height (2.48 m)
const XT = (esc.dims.xt - 4) * U;                            // where the upper floor starts
sBox(0xb7aecb, -40, 40, -0.2, 0, -40, 40);                   // tiled hall floor
const hallGrid = new THREE.GridHelper(80, 80, 0x9a90b4, 0x9a90b4); hallGrid.position.y = 0.01; station.add(hallGrid);
sBox(0x6f5f9a, -16, 18, 0, 8, -7.4, -7.0);                   // back wall
for (let i = -7; i <= 8; i++) for (let j = 0; j < 4; j++) if ((i + j) % 3) sBox(j === 1 ? 0x8573b0 : 0x7b6aa8, i * 2 - 0.9, i * 2 + 0.9, j * 1.9 + 0.1, j * 1.9 + 1.8, -7.0, -6.95);   // wall tiles
[[-12, 0xffd23c], [-8.6, 0x3ce8f0], [-5.2, 0xff8a3c]].forEach(([x, c]) => { sBox(0x14161f, x - 1.2, x + 1.2, 1.2, 3.4, -6.95, -6.85); sBox(c, x - 1.05, x + 1.05, 1.35, 3.25, -6.85, -6.8); });   // posters
sBox(0x3d55c8, XT, 18, UPY - 0.4, UPY, -7, 7);               // upper floor (mezzanine) slab
sBox(0x2a2450, XT, XT + 0.3, 0, UPY - 0.4, -7, -1.6);        // its face beside the escalator pit
sBox(0x2a2450, XT, XT + 0.3, 0, UPY - 0.4, 1.6, 7);
[[-1, -7, -1.6], [1, 1.6, 7]].forEach(([, z0, z1]) => { sBox(0x9fe8ff, XT - 0.05, XT + 0.05, UPY, UPY + 1.0, z0, z1).material.transparent = true; sBox(0x14161f, XT - 0.08, XT + 0.08, UPY + 1.0, UPY + 1.1, z0, z1); });   // glass railing
[[8, -4.5], [8, 4.5], [13, -4.5], [13, 4.5], [-10, -5.5], [-3, -5.5]].forEach(([x, z]) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 6.8, 10), toon(0xe8dcb4)); m.position.set(x, 3.4, z); m.castShadow = true; station.add(m); });   // pillars
sBox(0x4a3f78, -16, 18, 6.8, 7.2, -7.4, -1.2);               // roof over the back half (the front is open to the sky)
for (let x = -14; x <= 16; x += 4) sBox(0xfff4d0, x - 1.4, x + 1.4, 6.7, 6.8, -4.5, -4.2);   // light strips
for (let k = -2; k <= 2; k++) { const z = k * 1.1; sBox(0x8f93b8, -9.2, -8.6, 0, 1.0, z - 0.06, z + 0.06); sBox(0xffd23c, -9.25, -8.55, 1.0, 1.08, z - 0.1, z + 0.1); }   // ticket gates
sBox(0xe2733a, -6.5, -4.5, 0, 0.45, -6.4, -5.9);             // bench
const esc2 = escalator(THREE, (c) => toon(c)); station.add(esc2.root); esc2.root.position.set(0, esc.dims.FLOOR * U, -1.75);   // the DOWN escalator beside ours
