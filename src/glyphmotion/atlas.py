"""Glyph atlas: renders characters into small bitmaps and orders them by ink coverage,
so a brightness value can be mapped to the glyph that 'looks' that dark."""
import numpy as np
from PIL import Image, ImageDraw
from . import fonts

CHARSETS = {
    "ascii": " " + "".join(chr(c) for c in range(33, 127)),
    "code": " .,:;-=+*#%@<>/\\|{}[]()01",
    "minimal": " .:-=+*#%@",
    "binary": " 01",
    "blocks": " ░▒▓█",
    "dots": " ·•●",
}
_CACHE = {}


class Atlas:
    def __init__(self, cell, charset="ascii", font="mono-bold"):
        cw, ch = int(cell[0]), int(cell[1])
        chars = CHARSETS.get(charset, charset)
        ss = 4
        f = fonts.load(font, max(4, int(min(ch * 1.02, cw / 0.6) * ss)))
        items = []
        for c in dict.fromkeys(chars):
            im = Image.new("L", (cw * ss, ch * ss), 0)
            ImageDraw.Draw(im).text((cw * ss / 2, ch * ss / 2), c, font=f, fill=255, anchor="mm")
            g = np.asarray(im.resize((cw, ch), Image.BOX), np.float32) / 255.0
            items.append((float(g.mean()), c, g))
        items.sort(key=lambda t: t[0])
        uniq, last = [], -1
        for cov, c, g in items:                       # drop glyphs with near-identical coverage
            if cov - last > 0.004 or not uniq:
                uniq.append((cov, c, g)); last = cov
        mx = max(u[0] for u in uniq) or 1.0
        self.cov = np.array([u[0] / mx for u in uniq], np.float32)
        self.chars = "".join(u[1] for u in uniq)
        self.glyphs = np.stack([u[2] for u in uniq]).astype(np.float32)
        self.cell = (cw, ch)

    def pick(self, density):
        """density 0..1 (sparse..dense) -> glyph indices (nearest coverage)."""
        i = np.searchsorted(self.cov, np.clip(density, 0, 1)).clip(1, len(self.cov) - 1)
        lo, hi = self.cov[i - 1], self.cov[i]
        return np.where(np.abs(density - lo) < np.abs(density - hi), i - 1, i)


def get(cell, charset="ascii", font="mono-bold"):
    key = (tuple(cell), charset, font)
    if key not in _CACHE:
        _CACHE[key] = Atlas(cell, charset, font)
    return _CACHE[key]
