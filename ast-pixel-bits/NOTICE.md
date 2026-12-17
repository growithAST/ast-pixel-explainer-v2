# Credits and licences

**ast-pixel-bits** is made by Grow With AST. The 3D scenes, the pixel look, the merges, loop mode, the renderer,
the timing scripts, the music and sound-effect generators and the templates are ours.

**Music and sound effects:** the default music (`scripts/music.py`) and every sound effect (`scripts/sfx.py`) are
synthesised by our own code when you build a film. No recordings are included or downloaded. You may use the sound in
your videos, including monetized ones, with no credit needed. If you use your own song, you need the rights to it.

**8-Bit Machines** by **TechCM (TechCM Creative)** draws the 2D 8-bit cutaway. It is bundled **unchanged** in
`vendor/8bit-machines/` with its notice, as its licence allows ("use this skill to make videos, including commercial and
monetized videos, and share the unmodified skill with this notice intact"). Our film files change two of its values at
run time from our own code (`pixelkit.film.BAR` and `pixelkit.hud.Hud.title`); its files are never edited.
Credit "2D engine: 8-Bit Machines by TechCM" where you credit tools.

Bundled third-party code (in `template/assets/`):
- three.js r170 and its examples (`three.module.js`, `jsm/`): MIT, (c) three.js authors
- pmndrs postprocessing (`jsm/postprocessing.module.js`): Zlib, (c) Raoul van Rüschen
- GSAP (`gsap.min.js`): GreenSock standard "no charge" licence
- Press Start 2P font (`fonts/`): SIL Open Font License 1.1, (c) CodeMan38

Used at run time, not bundled: Playwright (Apache-2.0) + Chromium (BSD) draw the frames; FFmpeg (LGPL/GPL) encodes the MP4.
