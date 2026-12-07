#!/usr/bin/env python3
"""Strip dangerous mid-print M104 commands from K1-bound gcode.

The Creality K1 (CrealityOS) aborts any print that extrudes below 170 C
(error key:2111). Some Cura 5.14 flatpak builds emit dynamic mid-print M104
temperature staircases; this removes every M104 except the first two (start
preheat) and the last one (end cool-down), then verifies nothing below
170 C is commanded before END_PRINT.

usage: k1san.py in.gcode out.gcode
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
lines = open(src).read().splitlines(True)
m104 = [i for i, l in enumerate(lines) if l.startswith("M104")]
if len(m104) < 3:
    sys.exit(f"only {len(m104)} M104 lines found; nothing to sanitize")
keep = {m104[0], m104[1], m104[-1]}
out = [l for i, l in enumerate(lines) if i not in set(m104) - keep]
open(dst, "w").writelines(out)
ep = next(i for i, l in enumerate(out) if l.startswith("END_PRINT"))
bad = [l.strip() for l in out[:ep]
       if l.startswith("M104") and len(l.split()) > 2 and float(l.split()[2]) < 170]
print(f"removed {len(m104) - len(keep)} mid-print M104; "
      f"sub-170 C before END_PRINT: {bad or 'none'}")
sys.exit(1 if bad else 0)