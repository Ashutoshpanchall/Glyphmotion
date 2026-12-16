"""Cells -> pixels. The core ASCII renderer: density grid in, glyph raster (rgb + alpha) out."""
import numpy as np
from . import atlas as A, palettes as P

_B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16.0


def luminance(rgb):
    return (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]) / 255.0


def block_mean(a, ch, cw):
    """Average an (H,W[,C]) array into cells; crops to multiples of the cell size."""
    H, W = a.shape[:2]; gh, gw = H // ch, W // cw
    a = a[:gh * ch, :gw * cw]
    if a.ndim == 2:
        return a.reshape(gh, ch, gw, cw).mean((1, 3))
    return a.reshape(gh, ch, gw, cw, a.shape[2]).mean((1, 3))


def density_from_gray(gray, pal, contrast=1.0, gamma=1.0, invert=False):
    """Pixel brightness (0..1) -> glyph density (0..1), respecting the palette polarity."""
    g = np.clip((gray - 0.5) * contrast + 0.5, 0, 1) ** gamma
    d = 1.0 - g if pal.dark_on_light else g
    return 1.0 - d if invert else d


def cells_to_rgba(density, pal, cell, tone="accent", charset="ascii", font="mono-bold", dither=0.5,
                  rgb_cells=None, alpha_cells=None, wash=0.0, tone_shift=0.0):
    """density (gh,gw) -> (rgb float (H,W,3), alpha float (H,W)).

    dither  : static Bayer threshold (does not shimmer between frames -> temporally stable)
    wash    : 0..1 pale paper tint behind glyphs (gives the 'printed halftone' feel)
    rgb_cells: (gh,gw,3) use source colours instead of tone ramp
    """
    at = A.get(cell, charset, font); cw, ch = at.cell
    gh, gw = density.shape
    by = np.tile(_B4, (gh // 4 + 1, gw // 4 + 1))[:gh, :gw]
    idx = at.pick(np.clip(density + (by - 0.5) * dither * 0.18, 0, 1))
    glyph = at.glyphs[idx].transpose(0, 2, 1, 3).reshape(gh * ch, gw * cw)
    ramp_x = (1.0 - density) if pal.dark_on_light else density
    col = rgb_cells if rgb_cells is not None else P.tone_ramp(pal, tone, np.clip(ramp_x + tone_shift, 0, 1))
    col = np.repeat(np.repeat(col, ch, 0), cw, 1).astype(np.float32)
    ac = np.ones((gh, gw), np.float32) if alpha_cells is None else alpha_cells.astype(np.float32)
    ac_px = np.repeat(np.repeat(ac, ch, 0), cw, 1)
    a = glyph * ac_px
    if wash > 0:
        wc = np.array(pal.tones[tone][2], np.float32)
        wa = wash * ac_px
        at_ = a + wa * (1 - a)
        rgb = (col * a[..., None] + wc * (wa * (1 - a))[..., None]) / np.maximum(at_, 1e-4)[..., None]
        return rgb, at_
    return col, a
