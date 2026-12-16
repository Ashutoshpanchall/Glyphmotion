"""Layer types. Every layer: common props start/end/opacity/enter/exit + type-specific PARAMS."""
import os, math, re
import numpy as np
from PIL import Image, ImageDraw
from . import palettes as P, fonts, raster as R, fields as F, motion as M, textmask


def pct(v, ref):
    return float(v[:-1]) / 100.0 * ref if isinstance(v, str) and v.endswith("%") else float(v)


def blend(canvas, rgb, a, x, y, op=1.0):
    x, y = int(round(x)), int(round(y)); h, w = a.shape; H, W = canvas.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    sa = (a[y0 - y:y1 - y, x0 - x:x1 - x] * op)[..., None]
    dst = canvas[y0:y1, x0:x1]
    dst *= (1 - sa); dst += rgb[y0 - y:y1 - y, x0 - x:x1 - x] * sa


def overlay(canvas, bbox, fn, op=1.0, k=2):
    """Draw vector UI with PIL, supersampled, only inside bbox. fn(draw, P) where P(x,y)->supersampled px."""
    H, W = canvas.shape[:2]
    x0, y0 = max(int(bbox[0]), 0), max(int(bbox[1]), 0); x1, y1 = min(int(bbox[2]), W), min(int(bbox[3]), H)
    if x1 <= x0 or y1 <= y0:
        return
    w, h = x1 - x0, y1 - y0
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    fn(d, lambda x, y: ((x - x0) * k, (y - y0) * k), k)
    arr = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32)
    blend(canvas, arr[..., :3], arr[..., 3] / 255.0, x0, y0, op)


def ascii_patch(pal, rgb, alpha, cell, tone, charset, font, dither, contrast, gamma, wash, color_mode, invert=False):
    cw, ch = cell
    gc = R.block_mean(R.luminance(rgb), ch, cw); ac = R.block_mean(alpha, ch, cw)
    dens = R.density_from_gray(gc, pal, contrast, gamma, invert)
    rc = R.block_mean(rgb, ch, cw) if color_mode == "source" else None
    return R.cells_to_rgba(dens, pal, cell, tone, charset, font, dither, rc, ac, wash)


class Layer:
    TYPE = ""
    DOC = ""
    PARAMS = {}
    COMMON = {"start": "seconds (default 0)", "end": "seconds (default scene end)",
              "start_beat": "optional beat index overriding start", "end_beat": "optional beat index overriding end",
              "opacity": "0..1, animatable", "enter": "{type: fade|slide_up|slide_down|slide_left|slide_right, dur, dist}",
              "exit": "same as enter", "rect": "[x,y,w,h] px or '%' strings; animatable only with numeric px",
              "cell": "[cell_w, cell_h] glyph cell in px (default scene cell)", "tone": "palette tone name",
              "charset": "ascii|code|minimal|binary|blocks|dots or a literal string", "font": "mono-bold|mono|sans-bold|sans|path"}

    def __init__(self, spec, scene):
        self.spec, self.sc = spec, scene
        bt = scene.beats.times
        sb = spec.get("start_beat"); eb = spec.get("end_beat")
        self.start = float(bt[sb]) if sb is not None and 0 <= sb < len(bt) else float(spec.get("start", 0))
        self.end = float(bt[eb]) if eb is not None and 0 <= eb < len(bt) else float(spec.get("end", scene.duration))
        self.cache = {}

    def v(self, k, t, d=None):
        return M.resolve(self.spec.get(k, d), t)

    def rect(self, t, default=("0%", "0%", "100%", "100%")):
        x, y, w, h = self.v("rect", t, list(default))
        return pct(x, self.sc.w), pct(y, self.sc.h), pct(w, self.sc.w), pct(h, self.sc.h)

    @property
    def cell(self):
        return tuple(self.spec.get("cell", self.sc.cell))

    def anim(self, t):
        op, dx, dy = 1.0, 0.0, 0.0
        for key, tt, sign in (("enter", t - self.start, 1), ("exit", self.end - t, -1)):
            cfg = self.spec.get(key)
            if not cfg:
                continue
            u = M.EASE["out_cubic"](min(max(tt / cfg.get("dur", 0.4), 0), 1))
            if u >= 1:
                continue
            typ, dist = cfg.get("type", "fade"), cfg.get("dist", 60)
            op *= u
            if typ == "slide_up": dy += sign * (1 - u) * dist
            elif typ == "slide_down": dy -= sign * (1 - u) * dist
            elif typ == "slide_left": dx += sign * (1 - u) * dist
            elif typ == "slide_right": dx -= sign * (1 - u) * dist
        return op, dx, dy

    def render(self, canvas, t):
        if not (self.start <= t < self.end):
            return
        op, dx, dy = self.anim(t)
        op *= float(self.v("opacity", t, 1.0))
        if op > 0.002:
            self.draw(canvas, t, op, dx, dy)

    def draw(self, canvas, t, op, dx, dy):
        raise NotImplementedError


# ---------------------------------------------------------------- field
class FieldLayer(Layer):
    TYPE = "field"
    DOC = "Procedural ASCII motion (no image needed): plasma, waves, radial, rain, noise, scan, gradient, solid."
    PARAMS = {"kind": "plasma|waves|radial|rain|noise|scan|gradient|solid", "params": "kwargs for the field: scale, speed, length, seed, direction...",
              "contrast": "1.0", "floor": "values below this become empty (sparser look), default 0", "wash": "0..1 paper tint",
              "dither": "0..1 static dither (default .5)"}

    def draw(self, canvas, t, op, dx, dy):
        x, y, w, h = self.rect(t); cw, ch = self.cell
        gh, gw = int(h) // ch, int(w) // cw
        if gh < 1 or gw < 1:
            return
        d = F.field(self.spec.get("kind", "plasma"), t, gh, gw, **self.spec.get("params", {}))
        c = self.spec.get("contrast", 1.0); d = np.clip((d - .5) * c + .5, 0, 1)
        fl = self.spec.get("floor", 0.0)
        if fl: d = np.clip((d - fl) / (1 - fl), 0, 1)
        rgb, a = R.cells_to_rgba(d, self.sc.pal, (cw, ch), self.spec.get("tone", "accent"), self.spec.get("charset", "ascii"),
                                 self.spec.get("font", "mono-bold"), self.spec.get("dither", .5), wash=self.spec.get("wash", 0.0))
        blend(canvas, rgb, a, x + dx, y + dy, op)


# ---------------------------------------------------------------- image
class ImageLayer(Layer):
    TYPE = "image"
    DOC = ("Any picture -> character raster. Supports cut-out of a plain background, nested fine-grid 'detail' regions "
           "(e.g. a face), and 'repeat' echoes (scaled/mirrored/re-toned copies).")
    PARAMS = {"path": "image file (relative to the spec)", "fit": "cover|contain (default contain)", "focus": "0..1 vertical crop focus for cover",
              "cutout": "true: remove a plain background (distance from corner colour)", "cutout_range": "[lo,hi] colour distance, default [22,60]",
              "color_mode": "tone (palette ramp) | source (keep image colours)", "contrast": "1.2", "gamma": "1.0", "wash": "0..1",
              "dither": ".5", "invert": "false",
              "detail": "[{rect:[fx,fy,fw,fh] (fractions of the layer), cell:[w,h]}] finer grid regions",
              "repeat": "[{dx,dy,scale,mirror,tone,opacity,behind}] echoes; dx,dy px from the main image"}

    def _source(self):
        if "src" not in self.cache:
            p = self.spec["path"]
            if not os.path.isabs(p): p = os.path.join(self.sc.base_dir, p)
            img = Image.open(p).convert("RGB")
            arr = np.asarray(img, np.float32)
            alpha = np.ones(arr.shape[:2], np.float32)
            if self.spec.get("cutout"):
                k = 8; corners = np.concatenate([arr[:k, :k].reshape(-1, 3), arr[:k, -k:].reshape(-1, 3),
                                                 arr[-k:, :k].reshape(-1, 3), arr[-k:, -k:].reshape(-1, 3)])
                dist = np.linalg.norm(arr - np.median(corners, 0), axis=2)
                lo, hi = self.spec.get("cutout_range", [22, 60])
                alpha = np.clip((dist - lo) / (hi - lo), 0, 1).astype(np.float32)
            self.cache["src"] = (arr, alpha)
        return self.cache["src"]

    def _fit(self, w, h):
        arr, alpha = self._source(); ih, iw = arr.shape[:2]
        cover = self.spec.get("fit", "contain") == "cover"
        s = max(w / iw, h / ih) if cover else min(w / iw, h / ih)
        nw, nh = max(1, round(iw * s)), max(1, round(ih * s))
        rgb_i = np.asarray(Image.fromarray(arr.astype(np.uint8)).resize((nw, nh), Image.LANCZOS), np.float32)
        a_i = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).resize((nw, nh), Image.LANCZOS), np.float32) / 255
        out = np.zeros((h, w, 3), np.float32); oa = np.zeros((h, w), np.float32)
        ox = (w - nw) // 2; oy = int((h - nh) * (self.spec.get("focus", 0.5) if cover else 0.5))
        sx0, sy0 = max(-ox, 0), max(-oy, 0); dx0, dy0 = max(ox, 0), max(oy, 0)
        cw_, ch_ = min(nw - sx0, w - dx0), min(nh - sy0, h - dy0)
        out[dy0:dy0 + ch_, dx0:dx0 + cw_] = rgb_i[sy0:sy0 + ch_, sx0:sx0 + cw_]
        oa[dy0:dy0 + ch_, dx0:dx0 + cw_] = a_i[sy0:sy0 + ch_, sx0:sx0 + cw_]
        # percentile contrast stretch on the subject
        g = R.luminance(out); m = oa > .5
        if m.sum() > 50:
            lo, hi = np.percentile(g[m], [2, 98]); g2 = np.clip((g - lo) / max(hi - lo, 1e-3), 0, 1)
            out = np.clip(out * (g2 / np.maximum(g, 1e-3))[..., None], 0, 255) if self.spec.get("stretch", True) else out
        return out, oa

    def _patch(self, w, h, tone, mirror=False):
        key = (w, h, tone, mirror)
        if key in self.cache: return self.cache[key]
        s = self.spec; rgb, al = self._fit(w, h)
        common = dict(pal=self.sc.pal, tone=tone, charset=s.get("charset", "ascii"), font=s.get("font", "mono-bold"),
                      dither=s.get("dither", .5), contrast=s.get("contrast", 1.2), gamma=s.get("gamma", 1.0),
                      wash=s.get("wash", 0.0), color_mode=s.get("color_mode", "tone"), invert=s.get("invert", False))
        prgb, pa = ascii_patch(rgb=rgb, alpha=al, cell=self.cell, **common)
        for dt in s.get("detail", []):
            fx, fy, fw, fh = dt["rect"]; x0, y0, x1, y1 = int(fx * w), int(fy * h), int((fx + fw) * w), int((fy + fh) * h)
            fc = tuple(dt.get("cell", [4, 6]))
            sr, sa = ascii_patch(rgb=rgb[y0:y1, x0:x1], alpha=al[y0:y1, x0:x1], cell=fc, **common)
            hh, ww = min(sa.shape[0], prgb.shape[0] - y0), min(sa.shape[1], prgb.shape[1] - x0)
            prgb[y0:y0 + hh, x0:x0 + ww] = sr[:hh, :ww]; pa[y0:y0 + hh, x0:x0 + ww] = sa[:hh, :ww]
        if mirror: prgb, pa = prgb[:, ::-1], pa[:, ::-1]
        self.cache[key] = (np.ascontiguousarray(prgb), np.ascontiguousarray(pa))
        return self.cache[key]

    def draw(self, canvas, t, op, dx, dy):
        x, y, w, h = self.rect(t); w, h = int(w), int(h); tone = self.spec.get("tone", "accent")
        reps = self.spec.get("repeat", [])
        def put(r, behind):
            sc = r.get("scale", .6); ww, hh = max(8, int(w * sc)), max(8, int(h * sc))
            rgb, a = self._patch(ww, hh, r.get("tone", "secondary"), r.get("mirror", False))
            blend(canvas, rgb, a, x + w / 2 + r.get("dx", 0) - rgb.shape[1] / 2 + dx, y + h / 2 + r.get("dy", 0) - rgb.shape[0] / 2 + dy,
                  op * r.get("opacity", 1.0))
        for r in reps:
            if r.get("behind", True): put(r, True)
        rgb, a = self._patch(w, h, tone)
        blend(canvas, rgb, a, x + dx, y + dy, op)
        for r in reps:
            if not r.get("behind", True): put(r, False)


# ---------------------------------------------------------------- big_text (ASCII type)
def _reveal(text, spec, t, start):
    cfg = spec.get("reveal")
    if not cfg:
        return text, 1.0
    p = (t - start - cfg.get("delay", 0)) / max(cfg.get("dur", 0.8), 1e-3)
    typ = cfg.get("type", "typewriter")
    if typ == "typewriter": return M.typewriter(text, p), 1.0
    if typ == "decode": return M.decode(text, p, cfg.get("seed", 0)), 1.0
    if typ == "wipe": return text, min(max(p, 0), 1)
    return text, 1.0


class AsciiTextLayer(Layer):
    TYPE = "big_text"
    DOC = "Headline type rendered *as ASCII* (glyph mass follows the letter shapes). The signature look."
    PARAMS = {"text": "string, \\n for lines", "size": "font px (auto-shrinks to fit the rect)", "align": "left|center|right", "valign": "top|middle|bottom",
              "tracking": "em, e.g. -0.03", "spacing": "line spacing multiplier", "min_density": "0..1 floor for glyph mass inside letters (default .85)",
              "reveal": "{type: typewriter|decode|wipe, dur, delay}", "wash": "0..1", "tone_shift": "-1..1 shifts glyph colour along the tone ramp (default .5 = mid/saturated tone)"}

    def draw(self, canvas, t, op, dx, dy):
        x, y, w, h = self.rect(t); w, h = int(w), int(h); cw, ch = self.cell
        text, wipe = _reveal(self.spec["text"], self.spec, t, self.start)
        if not text.strip(): return
        m, _ = textmask.render_mask(text, w, h, self.spec.get("font", "sans-bold"), self.spec.get("size", 96), self.spec.get("align", "left"),
                                    self.spec.get("valign", "top"), self.spec.get("spacing", 1.0), self.spec.get("tracking", -0.03))
        if wipe < 1: m[:, int(w * wipe):] = 0
        dens = np.clip(R.block_mean(m, ch, cw) * 2.0, 0, 1)
        md = self.spec.get("min_density", .85); dens = np.where(dens > .12, np.maximum(dens, md), 0)
        rgb, a = R.cells_to_rgba(dens, self.sc.pal, (cw, ch), self.spec.get("tone", "accent"), self.spec.get("charset", "ascii"),
                                 self.spec.get("font_glyph", "mono-bold"), self.spec.get("dither", .3), alpha_cells=(dens > 0).astype(np.float32),
                                 wash=self.spec.get("wash", 0.0), tone_shift=self.spec.get("tone_shift", 0.5))
        blend(canvas, rgb, a, x + dx, y + dy, op)


class TextLayer(Layer):
    TYPE = "text"
    DOC = "Crisp (non-ASCII) typography for titles, tags, captions."
    PARAMS = {"text": "string", "size": "px", "color": "fg|bg|ui|tone name|#hex", "align": "left|center|right", "valign": "top|middle|bottom",
              "tracking": "em", "spacing": "line spacing", "reveal": "{type: typewriter|decode|wipe, dur, delay}", "font": "sans-bold|sans|mono-bold|mono|path"}

    def draw(self, canvas, t, op, dx, dy):
        x, y, w, h = self.rect(t); w, h = int(w), int(h)
        text, wipe = _reveal(self.spec["text"], self.spec, t, self.start)
        if not text.strip(): return
        m, _ = textmask.render_mask(text, w, h, self.spec.get("font", "sans-bold"), self.spec.get("size", 48), self.spec.get("align", "left"),
                                    self.spec.get("valign", "top"), self.spec.get("spacing", 1.0), self.spec.get("tracking", -0.02))
        if wipe < 1: m[:, int(w * wipe):] = 0
        col = np.array(P.color(self.sc.pal, self.spec.get("color", "fg")), np.float32)
        blend(canvas, np.broadcast_to(col, (h, w, 3)), m, x + dx, y + dy, op)


# ---------------------------------------------------------------- UI chrome
class BoxLayer(Layer):
    TYPE = "box"
    DOC = "Design-tool selection box with handles and optional label chip (the 'someone is editing this' look)."
    PARAMS = {"rect": "[x,y,w,h] px; animate with {kf:[[t,[x,y,w,h]],...]}", "handles": "corners|all|none", "label": "chip text", "stroke": "px (default 2)", "color": "ui|#hex"}

    def draw(self, canvas, t, op, dx, dy):
        x, y, w, h = self.rect(t); x += dx; y += dy
        col = P.color(self.sc.pal, self.spec.get("color", "ui")); st = self.spec.get("stroke", 2); hs = 9
        hm = self.spec.get("handles", "corners"); label = self.spec.get("label")
        pts = [(x, y), (x + w, y), (x, y + h), (x + w, y + h)] + ([(x + w / 2, y), (x + w / 2, y + h), (x, y + h / 2), (x + w, y + h / 2)] if hm == "all" else [])
        def fn(d, Pp, k):
            d.rectangle([*Pp(x, y), *Pp(x + w, y + h)], outline=col + (255,), width=int(st * k))
            if hm != "none":
                for px, py in pts:
                    d.rectangle([*Pp(px - hs / 2, py - hs / 2), *Pp(px + hs / 2, py + hs / 2)], fill=(255, 255, 255, 255), outline=col + (255,), width=int(1.5 * k))
            if label:
                f = fonts.load("sans-bold", 13 * k); tw = f.getlength(label) / k
                d.rectangle([*Pp(x, y - 26), *Pp(x + tw + 16, y - 4)], fill=col + (255,))
                d.text(Pp(x + 8, y - 15), label, font=f, fill=(255, 255, 255, 255), anchor="lm")
        overlay(canvas, (x - 20, y - 40, x + w + 20, y + h + 20), fn, op)


class CursorLayer(Layer):
    TYPE = "cursor"
    DOC = "Mouse cursor with optional name tag and click ripples. Drive x,y with keyframes."
    PARAMS = {"x": "px or {kf}", "y": "px or {kf}", "label": "name tag", "clicks": "[seconds,...] ripple times", "color": "ui|#hex tag colour"}

    def draw(self, canvas, t, op, dx, dy):
        x = float(self.v("x", t, 100)) + dx; y = float(self.v("y", t, 100)) + dy
        col = P.color(self.sc.pal, self.spec.get("color", "ui")); label = self.spec.get("label"); clicks = self.spec.get("clicks", [])
        arrow = [(0, 0), (0, 17), (4.5, 13), (8, 21), (11, 19.5), (7.5, 12), (13, 12)]
        def fn(d, Pp, k):
            for c in clicks:
                u = (t - c) / 0.35
                if 0 <= u <= 1:
                    r = 6 + 26 * u; d.ellipse([*Pp(x - r, y - r), *Pp(x + r, y + r)], outline=col + (int(200 * (1 - u)),), width=int(2 * k))
            d.polygon([Pp(x + a, y + b) for a, b in arrow], fill=(17, 17, 17, 255), outline=(255, 255, 255, 255))
            if label:
                f = fonts.load("sans-bold", 12 * k); tw = f.getlength(label) / k
                d.rounded_rectangle([*Pp(x + 12, y + 20), *Pp(x + 12 + tw + 14, y + 40)], radius=int(9 * k), fill=col + (255,))
                d.text(Pp(x + 19, y + 30), label, font=f, fill=(255, 255, 255, 255), anchor="lm")
        overlay(canvas, (x - 40, y - 40, x + 200, y + 80), fn, op)


# ---------------------------------------------------------------- panel (beat-switching card)
class PanelLayer(Layer):
    TYPE = "panel"
    DOC = "Rounded card containing an ASCII field + title; cycles through `items` on the beat. Use for model/product/feature switchers."
    PARAMS = {"items": "[{title, label, tone, field, params, lines:[typed mono lines]}]", "switch": "'beat' | 'beat/2' | seconds as number",
              "radius": "corner radius px (22)", "pop": "true: scale pop on each switch (default true)", "offset": "item index offset (use to desync left/right panels)"}

    def _card(self, item, since, t, w, h):
        pal = self.sc.pal; tone = item.get("tone", "accent"); cw, ch = self.cell
        base = np.array(pal.tones[tone][2] if pal.dark_on_light else pal.tones[tone][0], np.float32)
        card = np.broadcast_to(base, (h, w, 3)).copy()
        gh, gw = h // ch, w // cw
        d = F.field(item.get("field", "waves"), t, gh, gw, **item.get("params", {}))
        rgb, a = R.cells_to_rgba(d * .85, pal, (cw, ch), tone, "ascii", "mono-bold", .5)
        blend(card, rgb, a, 0, 0, .9)
        im = Image.fromarray(np.clip(card, 0, 255).astype(np.uint8)); dr = ImageDraw.Draw(im)
        txt = P.color(pal, "fg") if False else (255, 255, 255) if not pal.dark_on_light else pal.tones[tone][0]
        if item.get("label"):
            f = fonts.load("sans-bold", 13); x = 20
            for c in item["label"].upper():
                dr.text((x, 16), c, font=f, fill=txt); x += f.getlength(c) + 3
        m, _ = textmask.render_mask(item.get("title", ""), w - 40, int(h * .5), "sans-bold", 54, "left", "middle", 1.0, -0.02)
        a2 = np.asarray(im, np.float32); col = np.array(txt, np.float32)
        blend(a2, np.broadcast_to(col, m.shape + (3,)), m, 20, int(h * .22))
        im = Image.fromarray(a2.astype(np.uint8)); dr = ImageDraw.Draw(im)
        f = fonts.load("mono-bold", 14)
        for i, line in enumerate(item.get("lines", [])[:3]):
            dr.text((20, h - 62 + i * 19), M.typewriter(line, (since - i * .12) / .5), font=f, fill=txt)
        arr = np.asarray(im, np.float32)
        r = self.spec.get("radius", 22); mk = Image.new("L", (w * 2, h * 2), 0)
        ImageDraw.Draw(mk).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], radius=r * 2, fill=255)
        alpha = np.asarray(mk.resize((w, h), Image.LANCZOS), np.float32) / 255
        return arr, alpha

    def draw(self, canvas, t, op, dx, dy):
        x, y, w, h = self.rect(t); w, h = int(w), int(h); items = self.spec["items"]
        sw = self.spec.get("switch", "beat"); bt = self.sc.beats
        if sw == "beat" or str(sw).startswith("beat/"):
            n = int(str(sw).split("/")[1]) if "/" in str(sw) else 1
            bi = max(bt.index(t), 0); idx = bi // n; since = t - (bt.times[bi] if len(bt.times) else 0)
        else:
            every = float(sw); idx = int(max(t - self.start, 0) / every); since = (t - self.start) % every
        item = items[(idx + self.spec.get("offset", 0)) % len(items)]
        arr, alpha = self._card(item, since, t, w, h)
        u = M.EASE["out_back"](min(since / 0.16, 1)) if self.spec.get("pop", True) else 1.0
        s = 1 + 0.06 * (1 - u); flash = 1 + .25 * (1 - min(since / .16, 1))
        arr = np.clip(arr * flash, 0, 255)
        if abs(s - 1) > 1e-3:
            nw, nh = int(w * s), int(h * s)
            arr = np.asarray(Image.fromarray(arr.astype(np.uint8)).resize((nw, nh), Image.BILINEAR), np.float32)
            alpha = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).resize((nw, nh), Image.BILINEAR), np.float32) / 255
            ox, oy = (w - nw) / 2, (h - nh) / 2
        else:
            ox = oy = 0
        blend(canvas, arr, alpha, x + dx + ox, y + dy + oy, op)


# ---------------------------------------------------------------- bars (data)
class BarsLayer(Layer):
    TYPE = "bars"
    DOC = "ASCII bar chart that grows in or reacts to live audio spectrum."
    PARAMS = {"data": "[{label, value}] (optional when from_audio=true)", "from_audio": "true to drive bar heights from scene audio spectrum",
              "bands": "number of spectrum bands when from_audio=true (default 8)", "labels": "optional list of band labels",
              "max": "scale max (default max value)", "grow": "{dur, stagger, delay}", "gap": "0..1 gap between bars (.35)",
              "show_values": "true", "suffix": "appended to value labels, e.g. '%'"}

    def draw(self, canvas, t, op, dx, dy):
        x, y, w, h = self.rect(t); w, h = int(w), int(h); cw, ch = self.cell
        if self.spec.get("from_audio") and self.sc.audio:
            from . import audio as AU
            nb = int(self.spec.get("bands", len(self.spec.get("data", [])) or 8))
            if "spec" not in self.cache:
                self.cache["spec"] = AU.spectrum(self.sc.audio, nb, self.sc.fps)
            sp = self.cache["spec"]
            fi = min(max(int(t * self.sc.fps), 0), len(sp) - 1)
            labels = self.spec.get("labels") or [d["label"] for d in self.spec.get("data", [])] or [f"B{i + 1}" for i in range(nb)]
            data = [{"label": labels[i], "value": float(sp[fi, i]) * 100.0} for i in range(nb)]
            vmax = 100.0
            live = True
        else:
            data = self.spec["data"]
            vmax = self.spec.get("max") or max(d["value"] for d in data)
            live = False
        n = len(data)
        gcfg = self.spec.get("grow", {}); dur = gcfg.get("dur", .8); stg = gcfg.get("stagger", .12); dl = gcfg.get("delay", 0)
        label_h = 34; gh = (h - label_h - 26) // ch; gw = w // cw; gap = self.spec.get("gap", .35)
        slot = gw / n; bw = max(1, int(slot * (1 - gap)))
        dens = np.zeros((gh, gw), np.float32); tops = []
        for i, d in enumerate(data):
            p = 1.0 if live else M.EASE["out_cubic"](min(max((t - self.start - dl - i * stg) / dur, 0), 1))
            rows = int(round(d["value"] / vmax * gh * p))
            c0 = int(i * slot + (slot - bw) / 2)
            for r in range(rows):
                dens[gh - 1 - r, c0:c0 + bw] = 1.0 if r == rows - 1 else .55 + .35 * (r / max(gh, 1))
            tops.append((c0 + bw / 2, gh - rows, d, p))
        rgb, a = R.cells_to_rgba(dens, self.sc.pal, (cw, ch), self.spec.get("tone", "accent"), self.spec.get("charset", "ascii"), "mono-bold", .2,
                                 alpha_cells=(dens > 0).astype(np.float32))
        oy = 26
        blend(canvas, rgb, a, x + dx, y + oy + dy, op)
        fnt = fonts.load("sans-bold", 20); fv = fonts.load("sans-bold", 22)
        col = tuple(P.color(self.sc.pal, "fg"))
        def fn(dr, Pp, k):
            for cx, top, d, p in tops:
                lw = fnt.getlength(d["label"]) / k * 1
                dr.text(Pp(x + cx * cw, y + oy + gh * ch + 8), d["label"], font=fonts.load("sans-bold", 20 * k), fill=col + (255,), anchor="mt")
                if self.spec.get("show_values", True) and p > 0:
                    v = f"{d['value'] * p:.0f}{self.spec.get('suffix', '')}"
                    dr.text(Pp(x + cx * cw, y + oy + top * ch - 6), v, font=fonts.load("sans-bold", 22 * k), fill=col + (255,), anchor="ms")
        overlay(canvas, (x, y, x + w, y + h), fn, op)


# ---------------------------------------------------------------- effects
class EffectLayer(Layer):
    TYPE = "effect"
    DOC = "Full-frame finishing: scanlines, vignette, grain, beat_flash, beat_shake, beat_invert, beat_chromatic."
    PARAMS = {"kind": "scanlines|vignette|grain|beat_flash|beat_shake|beat_invert|beat_chromatic", "strength": "0..1 (default .15)", "gap": "scanline spacing px (3)", "decay": "beat decay (8)"}

    def draw(self, canvas, t, op, dx, dy):
        k = self.spec.get("kind", "scanlines"); s = self.spec.get("strength", .15) * op; H, W = canvas.shape[:2]
        if k == "scanlines":
            g = self.spec.get("gap", 3); canvas[::g] *= (1 - s)
        elif k == "vignette":
            if "vg" not in self.cache:
                yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
                self.cache["vg"] = np.clip(r - .5, 0, 1)[..., None] ** 1.5
            canvas *= (1 - s * 2.2 * self.cache["vg"])
        elif k == "grain":
            rng = np.random.default_rng(int(t * self.sc.fps)); canvas += rng.normal(0, 255 * s * .25, (H, W, 1)).astype(np.float32)
        elif k == "beat_flash":
            p = self.sc.beats.pulse(t, self.spec.get("decay", 8)); canvas += (255 - canvas) * p * s
        elif k == "beat_invert":
            p = self.sc.beats.pulse(t, self.spec.get("decay", 8)) * s
            canvas[:] = canvas * (1 - p) + (255.0 - canvas) * p
        elif k == "beat_shake":
            p = self.sc.beats.pulse(t, self.spec.get("decay", 10))
            rng = np.random.default_rng(int(t * self.sc.fps) + 17)
            amp = int(round(p * s * 28))
            if amp > 0:
                sx, sy = int(rng.integers(-amp, amp + 1)), int(rng.integers(-amp, amp + 1))
                canvas[:] = np.roll(np.roll(canvas, sy, axis=0), sx, axis=1)
        elif k == "beat_chromatic":
            p = self.sc.beats.pulse(t, self.spec.get("decay", 8))
            shift = int(round(p * s * 20))
            if shift > 0:
                canvas[:, :, 0] = np.roll(canvas[:, :, 0], shift, axis=1)
                canvas[:, :, 2] = np.roll(canvas[:, :, 2], -shift, axis=1)
        np.clip(canvas, 0, 255, out=canvas)


# ---------------------------------------------------------------- code
class CodeLayer(Layer):
    TYPE = "code"
    DOC = "Syntax/diff-aware code card with line numbers, highlights, and typing or line-by-line reveal."
    PARAMS = {"code": "code string (or lines: [...])", "title": "optional header label", "size": "font px (24)",
              "highlight_lines": "list of 1-based line numbers", "line_numbers": "true (default)",
              "reveal": "{type: typewriter|line_by_line, dur}"}

    def draw(self, canvas, t, op, dx, dy):
        x, y, w, h = self.rect(t)
        raw = self.spec.get("code")
        lines = raw.splitlines() if isinstance(raw, str) else list(self.spec.get("lines", []))
        sz = int(self.v("size", t, 24))
        hl = set(self.spec.get("highlight_lines", []))
        show_ln = self.spec.get("line_numbers", True)
        title = self.spec.get("title")
        rev = self.spec.get("reveal") or {}
        p = min(max((t - self.start) / max(rev.get("dur", 1.2), 1e-4), 0.0), 1.0) if rev else 1.0
        rtype = rev.get("type", "line_by_line")
        if rtype == "typewriter":
            joined = "\n".join(lines)
            lines = M.typewriter(joined, p).splitlines() if joined else []
        elif rev:
            lines = lines[:max(1, int(math.ceil(len(lines) * p)))] if p > 0 else []

        bg = tuple(P.color(self.sc.pal, self.spec.get("bg", "bg")))
        fg = tuple(P.color(self.sc.pal, self.spec.get("color", "fg")))
        ui = tuple(P.color(self.sc.pal, "ui"))
        acc = tuple(P.color(self.sc.pal, self.spec.get("tone", "accent")))
        sec = tuple(P.color(self.sc.pal, "secondary"))
        neu = tuple(P.color(self.sc.pal, "neutral"))
        card_bg = tuple(int(0.82 * bg[i] + 0.18 * neu[i]) for i in range(3))

        def fn(dr, Pp, k):
            rad = 14 * k
            dr.rounded_rectangle([Pp(x + dx, y + dy), Pp(x + dx + w, y + dy + h)], radius=rad, fill=card_bg + (235,), outline=ui + (180,), width=max(1, 2 * k))
            top_y = y + dy + 18
            if title:
                dr.text(Pp(x + dx + 20, y + dy + 14), title, font=fonts.load("mono-bold", int(sz * 0.8) * k), fill=neu + (255,))
                top_y += int(sz * 1.4)
            fnt = fonts.load("mono-bold", sz * k)
            lh = int(sz * 1.45)
            for idx, ln in enumerate(lines, 1):
                ly = top_y + (idx - 1) * lh
                if ly + lh > y + dy + h - 10:
                    break
                if idx in hl:
                    dr.rectangle([Pp(x + dx + 8, ly - 2), Pp(x + dx + w - 8, ly + lh - 4)], fill=acc + (45,))
                lx = x + dx + 20
                if show_ln:
                    dr.text(Pp(lx, ly), f"{idx:2d}", font=fnt, fill=neu + (200,))
                    lx += int(sz * 2.1)
                col = acc if (idx in hl or ln.startswith("+")) else (sec if ln.startswith("-") else fg)
                dr.text(Pp(lx, ly), ln, font=fnt, fill=col + (255,))

        overlay(canvas, (x + dx - 4, y + dy - 4, x + dx + w + 4, y + dy + h + 4), fn, op)


# ---------------------------------------------------------------- terminal
class TerminalLayer(Layer):
    TYPE = "terminal"
    DOC = "Terminal window with typed command and sequential output lines."
    PARAMS = {"prompt": "prompt prefix (default '$ ')", "command": "command typed in", "output": "list of output lines or string",
              "title": "window title ('terminal')", "size": "font px (24)", "type_dur": "seconds to type command (1.0)", "line_step": "seconds per output line (.25)"}

    def draw(self, canvas, t, op, dx, dy):
        x, y, w, h = self.rect(t)
        prompt = self.spec.get("prompt", "$ ")
        cmd = self.spec.get("command", "")
        raw_out = self.spec.get("output", [])
        out_lines = raw_out.splitlines() if isinstance(raw_out, str) else list(raw_out)
        sz = int(self.v("size", t, 24))
        tdur = max(float(self.spec.get("type_dur", 1.0)), 1e-4)
        lstep = max(float(self.spec.get("line_step", 0.25)), 1e-4)
        el = max(0.0, t - self.start)
        typed = M.typewriter(cmd, min(el / tdur, 1.0))
        n_out = max(0, int((el - tdur) / lstep) + 1) if el >= tdur else 0
        vis_out = out_lines[:n_out]
        title = self.spec.get("title", "terminal")

        bg = tuple(P.color(self.sc.pal, "bg"))
        fg = tuple(P.color(self.sc.pal, self.spec.get("color", "fg")))
        acc = tuple(P.color(self.sc.pal, self.spec.get("tone", "accent")))
        neu = tuple(P.color(self.sc.pal, "neutral"))
        card_bg = tuple(int(0.85 * bg[i] + 0.15 * neu[i]) for i in range(3))

        def fn(dr, Pp, k):
            dr.rounded_rectangle([Pp(x + dx, y + dy), Pp(x + dx + w, y + dy + h)], radius=14 * k, fill=card_bg + (240,), outline=neu + (180,), width=max(1, 2 * k))
            dr.text(Pp(x + dx + 20, y + dy + 14), title, font=fonts.load("mono-bold", int(sz * 0.78) * k), fill=neu + (220,))
            fnt = fonts.load("mono-bold", sz * k)
            lh = int(sz * 1.45)
            cy = y + dy + 18 + int(sz * 1.4)
            cursor_ch = "_" if int(t * 2) % 2 == 0 and el < tdur else ""
            dr.text(Pp(x + dx + 20, cy), f"{prompt}{typed}{cursor_ch}", font=fnt, fill=acc + (255,))
            for i, ln in enumerate(vis_out):
                ly = cy + (i + 1) * lh
                if ly + lh > y + dy + h - 10:
                    break
                dr.text(Pp(x + dx + 20, ly), ln, font=fnt, fill=fg + (255,))

        overlay(canvas, (x + dx - 4, y + dy - 4, x + dx + w + 4, y + dy + h + 4), fn, op)


# ---------------------------------------------------------------- captions
def _parse_srt_time(s):
    h, m, rest = s.strip().replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(rest)


def parse_captions(path):
    """Parse .srt or .vtt file -> list of {start, end, text}."""
    txt = open(path, encoding="utf-8").read()
    cues = []
    for block in re.split(r"\r?\n\r?\n+", txt.strip()):
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        ts_idx = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if ts_idx is None:
            continue
        a, b = lines[ts_idx].split("-->")[:2]
        cues.append({"start": _parse_srt_time(a), "end": _parse_srt_time(b.split()[0]), "text": "\n".join(lines[ts_idx + 1:])})
    return cues


class CaptionsLayer(Layer):
    TYPE = "captions"
    DOC = "Timed subtitles/lyrics from an .srt/.vtt file or inline cues list."
    PARAMS = {"path": "path to .srt/.vtt file (relative to spec)", "cues": "[{start, end, text}]",
              "size": "font px (38)", "bg_pill": "true (default rounded pill behind text)"}

    def _cues(self):
        if "cues" not in self.cache:
            if "cues" in self.spec:
                self.cache["cues"] = self.spec["cues"]
            elif "path" in self.spec:
                p = self.spec["path"]
                p = p if os.path.isabs(p) else os.path.join(self.sc.base_dir, p)
                self.cache["cues"] = parse_captions(p)
            else:
                self.cache["cues"] = []
        return self.cache["cues"]

    def draw(self, canvas, t, op, dx, dy):
        active = next((c for c in self._cues() if c["start"] <= t <= c["end"]), None)
        if not active:
            return
        x, y, w, h = self.rect(t, ("8%", "78%", "84%", "14%"))
        sz = int(self.v("size", t, 38))
        fg = tuple(P.color(self.sc.pal, self.spec.get("color", "fg")))
        bg = tuple(P.color(self.sc.pal, "bg"))
        pill = self.spec.get("bg_pill", True)

        def fn(dr, Pp, k):
            fnt = fonts.load(self.spec.get("font", "sans-bold"), sz * k)
            cx, cy = x + dx + w / 2, y + dy + h / 2
            if pill:
                bb = dr.multiline_textbbox(Pp(cx, cy), active["text"], font=fnt, anchor="mm", align="center")
                pad = 14 * k
                dr.rounded_rectangle([(bb[0] - pad, bb[1] - pad * 0.7), (bb[2] + pad, bb[3] + pad * 0.7)], radius=12 * k, fill=bg + (215,))
            dr.multiline_text(Pp(cx, cy), active["text"], font=fnt, fill=fg + (255,), anchor="mm", align="center")

        overlay(canvas, (x + dx - 20, y + dy - 20, x + dx + w + 20, y + dy + h + 20), fn, op)


# ---------------------------------------------------------------- group
class GroupLayer(Layer):
    TYPE = "group"
    DOC = "Composite child layers with shared timing, opacity, offset, and enter/exit."
    PARAMS = {"layers": "list of child layer specs", "offset": "[dx, dy] px (animatable)", "time_offset": "seconds subtracted from t for children (0)"}

    def __init__(self, spec, scene):
        super().__init__(spec, scene)
        self.children = []
        for i, cs in enumerate(spec.get("layers", [])):
            ct = cs.get("type")
            if ct not in LAYERS:
                raise ValueError(f"group.layers[{i}]: unknown type '{ct}'. choices: {', '.join(LAYERS)}")
            self.children.append(LAYERS[ct](cs, scene))

    def draw(self, canvas, t, op, dx, dy):
        ox, oy = self.v("offset", t, [0.0, 0.0])
        sx, sy = int(round(dx + ox)), int(round(dy + oy))
        ct = t - float(self.spec.get("time_offset", 0.0))
        if op >= 0.998 and sx == 0 and sy == 0:
            for ch in self.children:
                ch.render(canvas, ct)
            return
        tmp = canvas.copy()
        for ch in self.children:
            ch.render(tmp, ct)
        H, W = canvas.shape[:2]
        x0, y0 = max(sx, 0), max(sy, 0); x1, y1 = min(W + sx, W), min(H + sy, H)
        if x1 > x0 and y1 > y0:
            dst = canvas[y0:y1, x0:x1]
            dst *= (1.0 - op)
            dst += tmp[y0 - sy:y1 - sy, x0 - sx:x1 - sx] * op


LAYERS = {c.TYPE: c for c in (FieldLayer, ImageLayer, AsciiTextLayer, TextLayer, BoxLayer, CursorLayer, PanelLayer, BarsLayer, EffectLayer, CodeLayer, TerminalLayer, CaptionsLayer, GroupLayer)}
