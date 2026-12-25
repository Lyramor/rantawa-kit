"""Jahit ubin render jadi lembar pratinjau, maksimal 6 per lembar.

    ~/.venvs/tools/bin/python sheet.py keluaran.jpg id_f id_b ...
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TILES = Path("/private/tmp/claude-501/s/189422828807/scratchpad/props/tiles")
out, *names = sys.argv[1:]
cols = 3 if len(names) > 2 else len(names)
rows = -(-len(names) // cols)
im = Image.new("RGB", (cols * 640, rows * 640), "#E4D3B8")
f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf", 24)
for i, n in enumerate(names):
    t = Image.open(TILES / f"{n}.jpg").resize((636, 636), Image.LANCZOS)
    im.paste(t, (i % cols * 640, i // cols * 640))
    ImageDraw.Draw(im).text((i % cols * 640 + 14, i // cols * 640 + 10), n, font=f, fill="#3A302C")
im.save(out, quality=88)
