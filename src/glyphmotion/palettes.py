"""Palettes: the colour half of the design language.

A palette has a background, a foreground (text) colour, a UI colour (selection boxes, cursors)
and named *tones*. A tone is a 3-stop ramp (dark, mid, light) used to colour glyphs by density.
Standard tone names: accent, secondary, neutral. Add your own freely.
"""
from dataclasses import dataclass
import numpy as np


def hx(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


@dataclass
class Palette:
    name: str
    bg: tuple
    fg: tuple
    ui: tuple
    tones: dict
    dark_on_light: bool = True   # True: dense glyphs are dark ink on a light page. False: glowing glyphs on dark.


PRESETS = {
    "magenta-teal": Palette("magenta-teal", hx("FAFAFC"), hx("FA3392"), hx("2B74D9"), {
        "accent": (hx("3A1030"), hx("FA3392"), hx("FFD6EA")),
        "secondary": (hx("16282C"), hx("548084"), hx("A0CED0")),
        "neutral": (hx("26243A"), hx("55536B"), hx("DCDAE6"))}),
    "paper-mono": Palette("paper-mono", hx("F4F1EA"), hx("111111"), hx("D93A00"), {
        "accent": (hx("111111"), hx("555555"), hx("D8D4C8")),
        "secondary": (hx("5A1A00"), hx("D93A00"), hx("FFD2BF")),
        "neutral": (hx("222222"), hx("777777"), hx("E6E2D6"))}),
    "terminal": Palette("terminal", hx("05080A"), hx("39FF88"), hx("00D1FF"), {
        "accent": (hx("0B3D1F"), hx("1FBF5B"), hx("B6FFD3")),
        "secondary": (hx("00323D"), hx("00A9C8"), hx("B8F4FF")),
        "neutral": (hx("1E2A2A"), hx("4D6B66"), hx("C9E6DF"))}, False),
    "amber": Palette("amber", hx("0B0906"), hx("FFB000"), hx("FFE08A"), {
        "accent": (hx("3D2A00"), hx("FFB000"), hx("FFF0C2")),
        "secondary": (hx("3A1200"), hx("FF6A1A"), hx("FFD2B0")),
        "neutral": (hx("2A2418"), hx("7A6A48"), hx("E8DCC0"))}, False),
    "blueprint": Palette("blueprint", hx("0B2A55"), hx("FFFFFF"), hx("FFD166"), {
        "accent": (hx("123B7A"), hx("5EA0FF"), hx("E6F1FF")),
        "secondary": (hx("5A3A00"), hx("FFD166"), hx("FFF3CC")),
        "neutral": (hx("173A6B"), hx("6F8FBF"), hx("DCE8FF"))}, False),
    "sunset": Palette("sunset", hx("1A0F2E"), hx("FF7A59"), hx("7DF9FF"), {
        "accent": (hx("4A1330"), hx("FF7A59"), hx("FFE0C9")),
        "secondary": (hx("1D2F5F"), hx("6C7CFF"), hx("D6DBFF")),
        "neutral": (hx("2C2144"), hx("7A6F9B"), hx("E9E4F5"))}, False),
}


def get(p):
    """Accept a Palette, a preset name, or a dict ({'base': name, 'bg': '#hex', 'tones': {...}})."""
    if isinstance(p, Palette):
        return p
    if p is None:
        return PRESETS["magenta-teal"]
    if isinstance(p, str):
        if p not in PRESETS:
            raise ValueError(f"unknown palette '{p}'. choices: {', '.join(PRESETS)}")
        return PRESETS[p]
    base = PRESETS[p.get("base", "magenta-teal")]
    tones = dict(base.tones)
    for k, v in p.get("tones", {}).items():
        tones[k] = tuple(hx(c) for c in v)
    return Palette(p.get("name", "custom"), hx(p["bg"]) if "bg" in p else base.bg,
                   hx(p["fg"]) if "fg" in p else base.fg, hx(p["ui"]) if "ui" in p else base.ui,
                   tones, p.get("dark_on_light", base.dark_on_light))


def color(pal, name_or_hex):
    """'fg' | 'bg' | 'ui' | '#RRGGBB' | tone name -> mid colour tuple."""
    if isinstance(name_or_hex, (list, tuple)):
        return tuple(name_or_hex)
    if name_or_hex in ("fg", "bg", "ui"):
        return getattr(pal, name_or_hex)
    if isinstance(name_or_hex, str) and name_or_hex.startswith("#"):
        return hx(name_or_hex)
    return pal.tones[name_or_hex][1]


def tone_ramp(pal, tone, x):
    """x in [0,1] (0 darkest stop .. 1 lightest stop) -> (...,3) float colours."""
    d, m, l = [np.array(c, np.float32) for c in pal.tones[tone]]
    x = np.clip(x, 0, 1)[..., None]
    return np.where(x < 0.5, d + (m - d) * (x / 0.5), m + (l - m) * ((x - 0.5) / 0.5))
