"""Scene = JSON spec -> frames. The spec is the whole interface between an AI author and the renderer."""
import json, os, re
import numpy as np
from . import palettes, motion
from .layers import LAYERS

SIZE_PRESETS = {
    "4:5": [1080, 1350],
    "9:16": [1080, 1920],
    "16:9": [1920, 1080],
    "1:1": [1080, 1080],
}
_VAR_RE = re.compile(r"\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}")


def apply_vars(obj, variables):
    """Recursively substitute {{key}} placeholders in a scene spec."""
    if not variables:
        return obj
    if isinstance(obj, str):
        m = _VAR_RE.fullmatch(obj)
        if m and m.group(1) in variables:
            return variables[m.group(1)]
        return _VAR_RE.sub(lambda mm: str(variables[mm.group(1)]) if mm.group(1) in variables else mm.group(0), obj)
    if isinstance(obj, list):
        return [apply_vars(x, variables) for x in obj]
    if isinstance(obj, dict):
        return {k: apply_vars(v, variables) for k, v in obj.items()}
    return obj


def resolve_size(size):
    """Resolve [w, h] or aspect preset ('9:16', '16:9', '1:1', '4:5') -> (w, h)."""
    if isinstance(size, str):
        if size not in SIZE_PRESETS:
            raise SpecError(f"unknown size preset '{size}'. choices: {', '.join(SIZE_PRESETS)}")
        return SIZE_PRESETS[size]
    return size


class SpecError(ValueError):
    pass


class Scene:
    def __init__(self, spec, base_dir=".", variables=None, size_override=None):
        if variables:
            spec = apply_vars(spec, variables)
        self.spec, self.base_dir = spec, base_dir
        self.w, self.h = resolve_size(size_override or spec.get("size", [1080, 1350]))
        self.fps = spec.get("fps", 30)
        self.duration = float(spec.get("duration", 5.0))
        self.pal = palettes.get(spec.get("palette"))
        self.cell = tuple(spec.get("cell", [8, 12]))
        self.audio = spec.get("audio")
        if self.audio and not os.path.isabs(self.audio):
            self.audio = os.path.join(base_dir, self.audio)
        self.beats = self._beats(spec.get("beats"))
        self.layers = []
        for i, ls in enumerate(spec.get("layers", [])):
            t = ls.get("type")
            if t not in LAYERS:
                raise SpecError(f"layers[{i}]: unknown type '{t}'. choices: {', '.join(LAYERS)}")
            self.layers.append(LAYERS[t](ls, self))
        bg = spec.get("background")
        self._bg = None
        if isinstance(bg, dict) and "gradient" in bg:
            a, b = (np.array(palettes.color(self.pal, c), np.float32) for c in bg["gradient"])
            u = np.linspace(0, 1, self.h, dtype=np.float32)[:, None, None]
            self._bg = np.broadcast_to(a + (b - a) * u, (self.h, self.w, 3)).copy()

    @classmethod
    def from_file(cls, path, variables=None, size_override=None):
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f), os.path.dirname(os.path.abspath(path)), variables=variables, size_override=size_override)

    @property
    def n_frames(self):
        return int(round(self.duration * self.fps))

    def _beats(self, b):
        if not b:
            return motion.Beats()
        if "times" in b:
            return motion.Beats(b["times"], b.get("bpm"))
        if "bpm" in b:
            return motion.Beats.from_bpm(b["bpm"], b.get("offset", 0.0), self.duration + 1)
        if b.get("from_audio") and self.audio:
            from .audio import analyze
            r = analyze(self.audio)
            return motion.Beats(r["beats"], r["bpm"])
        raise SpecError("beats: give {bpm, offset} | {times: [...]} | {from_audio: true} with an 'audio' path")

    def frame(self, t):
        """Render time t (seconds) -> uint8 (H,W,3)."""
        canvas = self._bg.copy() if self._bg is not None else np.empty((self.h, self.w, 3), np.float32)
        if self._bg is None:
            canvas[:] = np.array(self.pal.bg, np.float32)
        for L in self.layers:
            L.render(canvas, t)
        return np.clip(canvas, 0, 255).astype(np.uint8)
