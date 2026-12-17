#!/usr/bin/env python3
"""Find when every sentence of the voiceover is spoken:  python3 align.py voice.mp3 script.txt --out timing.json
(before the voice exists:  python3 align.py --estimate script.txt --out timing.json)   Created by TechCM."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixelkit.timing import main
main()
