"""Text -> coverage mask (used by both crisp text and ASCII-ified big type)."""
import numpy as np
from PIL import Image, ImageDraw
from . import fonts


def _width(line, f, tracking, size):
    if tracking:
        return sum(f.getlength(c) + tracking * size for c in line) - tracking * size
    return f.getlength(line)


def render_mask(text, w, h, font="sans-bold", size=64, align="left", valign="top",
                spacing=1.0, tracking=0.0, fit=True):
    """Returns (mask float (h,w) 0..1, final_size). tracking is in em (e.g. -0.03). fit shrinks to the box width."""
    w, h = int(w), int(h)
    lines = text.split("\n")
    size = float(size)
    while True:
        f = fonts.load(font, round(size))
        widest = max(_width(l, f, tracking, size) for l in lines)
        if not fit or (widest <= w and size * 1.02 * spacing * len(lines) <= h) or size <= 8:
            break
        size -= 1
    lh = size * 1.02 * spacing
    total = lh * len(lines)
    y0 = {"top": 0, "middle": (h - total) / 2, "bottom": h - total}[valign]
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    for i, line in enumerate(lines):
        lw = _width(line, f, tracking, size)
        x = {"left": 0, "center": (w - lw) / 2, "right": w - lw}[align]
        y = y0 + i * lh
        if tracking:
            for c in line:
                d.text((x, y), c, font=f, fill=255); x += f.getlength(c) + tracking * size
        else:
            d.text((x, y), line, font=f, fill=255)
    return np.asarray(im, np.float32) / 255.0, size
