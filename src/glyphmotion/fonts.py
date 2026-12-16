"""Font discovery. Nothing is bundled: system fonts, ./fonts, or $GLYPHMOTION_FONTS are searched."""
import os, glob
from PIL import ImageFont

_HERE = os.path.dirname(os.path.abspath(__file__))
_DIRS = [os.environ.get("GLYPHMOTION_FONTS", ""), os.path.join(_HERE, "..", "..", "fonts"), "fonts",
         "/usr/share/fonts", "/usr/local/share/fonts", "/Library/Fonts", "/System/Library/Fonts",
         "/System/Library/Fonts/Supplemental", os.path.expanduser("~/.fonts"),
         os.path.expanduser("~/Library/Fonts"), "C:/Windows/Fonts"]
_WANT = {
    "mono-bold": ["DejaVuSansMono-Bold", "LiberationMono-Bold", "Menlo", "consolab", "CourierNew-Bold", "cour"],
    "mono": ["DejaVuSansMono", "LiberationMono-Regular", "Menlo", "consola"],
    "sans-bold": ["Inter-ExtraBold", "Inter-Bold", "DejaVuSans-Bold", "LiberationSans-Bold", "Arial Bold", "arialbd"],
    "sans": ["Inter-Medium", "Inter-Regular", "DejaVuSans", "LiberationSans-Regular", "Arial", "arial"],
}
_cache = {}


def find(kind):
    if os.path.isfile(kind):
        return kind
    for stem in _WANT.get(kind, [kind]):
        for d in _DIRS:
            if not d or not os.path.isdir(d):
                continue
            for ext in ("ttf", "otf", "ttc"):
                hits = glob.glob(os.path.join(d, "**", stem + "." + ext), recursive=True)
                if hits:
                    return hits[0]
    return None


def load(kind, size):
    key = (kind, int(size))
    if key not in _cache:
        path = find(kind)
        try:
            _cache[key] = ImageFont.truetype(path, int(size)) if path else ImageFont.load_default(int(size))
        except Exception:
            _cache[key] = ImageFont.load_default()
    return _cache[key]
