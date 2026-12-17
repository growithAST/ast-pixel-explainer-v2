"""pixelkit - the 8-Bit Machines engine. Created by TechCM.

from pixelkit import *   gives: Show, Canvas, Cam, parts (as P), easing helpers, THEMES, BAR.
"""
from .core import (W, H, HW, HH, OW, OH, FPS, TAU, THEMES, Canvas, Cam, rgb, mix, shade, clamp, lerp, smooth, ease_in, ease_out,
                   ease_io, back, pop, ramp, rnd)
from .film import Show, State, BAR, LENGTHS, ffmpeg
from .clock import Clock, Track
from . import parts, synth, hud, core, timing
from . import parts as P

__all__ = ["W", "H", "HW", "HH", "OW", "OH", "FPS", "TAU", "THEMES", "Canvas", "Cam", "rgb", "mix", "shade", "clamp", "lerp", "smooth",
           "ease_in", "ease_out", "ease_io", "back", "pop", "ramp", "rnd", "Show", "State", "BAR", "LENGTHS", "ffmpeg", "Clock", "Track",
           "parts", "P", "synth", "hud", "core", "timing"]
