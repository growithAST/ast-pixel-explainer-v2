// ast-pixel-bits timeline. scripts/fit_film.py rewrites the lines marked "fit" (never edit them by hand).
// 0 .. J1          : 3D intro   (object on the road -> x-ray -> dive to the inside part -> SLOWING)
// J1 .. J2         : the 2D 8-bit cutaway (assets/engine2d.mp4, made with 8-Bit Machines by TechCM)
// J2 .. DUR        : 3D outro   ("line": pull out -> solid -> FLOOR IT -> out of frame;
//                                "loop": pull out -> solid -> back to the opening shot, last frame = first frame)
window.BEAT = 60 / 136;                 // fit: music bed BPM
window.MODE = "line";                   // fit: "line" (start -> end) | "loop" (ends on the first frame)
window.CLIP_BEATS = 32;                 // fit: 2D chapters (hook end -> end of REAL SPEED), in beats
window.J1 = 16;                         // 3D -> 2D join (beats)
window.J2 = window.J1 + window.CLIP_BEATS;   // 2D -> 3D join (beats)
window.OUT_BEATS = 16;                  // 3D outro length (beats)
window.DUR_BEATS = window.J2 + window.OUT_BEATS;
window.DUR = window.DUR_BEATS * window.BEAT;
window.b = (n) => n * window.BEAT;
window.LOOK = { w: 180, h: 320, mode: 1, levels: 6, dither: 1, bloom: false };   // look #2 "8-bit = 2D part" (chosen 2026-12-17)
window.PART_LABEL = "4-CYLINDER ENGINE";   // fit: label pinned to the inside part in the 3D dive
