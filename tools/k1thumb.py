#!/usr/bin/env python3
"""Embed a rendered 96x96 toolpath preview into a gcode as a Creality thumbnail.

The K1 firmware extracts thumbnails embedded with Creality's own convention:

    ; png begin <w>*<h> <byte-length>
    ; <base64 chunks, 78 chars>
    ; png end

Verified on 2026-12-07: files uploaded with such a block get a real PNG at
/downloads/humbnail/<name>.png (shown on the LCD); files without it get the
built-in placeholder. Cura/Marlin thumbnail conventions are ignored.

A second `; png begin 300*300` block does not populate the LCD's large preview
screen (still the generic `defData/file_preview.png`), so this tool stays at 96.

usage: k1thumb.py IN.gcode [OUT.gcode]   (default OUT = IN, in place)
"""
import base64, re, sys
from PIL import Image, ImageDraw

SRC = sys.argv[1]
DST = sys.argv[2] if len(sys.argv) > 2 else SRC
SIZE = 96

lines = open(SRC).read().splitlines(True)
# strip a pre-existing embedded block so re-runs replace it
if lines and lines[0].startswith("; png begin"):
    i = next((j for j, l in enumerate(lines) if l.startswith("; png end")), 0)
    lines = lines[i + 1:]

segs, x, y, typ = [], None, None, "OTHER"
COLORS = {"WALL-OUTER": (41, 182, 246, 255), "WALL-INNER": (129, 212, 250, 255),
          "SKIN": (179, 229, 252, 255), "FILL": (144, 164, 174, 255),
          "SUPPORT": (200, 200, 200, 255), "SKIRT": (255, 171, 64, 255)}
for line in lines:
    if line.startswith(";TYPE:"):
        typ = line[6:].strip()
    elif line.startswith("G1 ") or line.startswith("G0 "):
        nx, ny = x, y
        m = re.search(r"X([\d.-]+)", line); nx = float(m.group(1)) if m else nx
        m = re.search(r"Y([\d.-]+)", line); ny = float(m.group(1)) if m else ny
        if "E" in line and x is not None and nx is not None and ny is not None and (nx, ny) != (x, y):
            segs.append((x, y, nx, ny, typ))
        x, y = nx, ny

img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
if segs:
    d = ImageDraw.Draw(img)
    xs = [p for s in segs for p in (s[0], s[2])]
    ys = [p for s in segs for p in (s[1], s[3])]
    minx, miny = min(xs), min(ys)
    sc = (SIZE - 8) / max(max(xs) - minx, max(ys) - miny, 1e-6)
    for x0, y0, x1, y1, t in segs:
        d.line((4 + (x0 - minx) * sc, 4 + (y1 - miny) * sc,
                4 + (x1 - minx) * sc, 4 + (y1 - miny) * sc),
               fill=COLORS.get(t, (150, 150, 150, 255)), width=1)
img.save("/tmp/k1thumb.png")
blob = open("/tmp/k1thumb.png", "rb").read()
b64 = base64.b64encode(blob).decode()
head = [f"; png begin {SIZE}*{SIZE} {len(blob)}"]
head += ["; " + b64[i:i + 78] for i in range(0, len(b64), 78)]
head += ["; png end", ""]
open(DST, "w").write("\n".join(head) + "".join(lines))
print(f"embedded {len(blob)}B preview ({len(segs)} segments) into {DST}")