import argparse, csv, json, os, re, sys, time
from . import __version__, palettes, fonts
from .scene import SIZE_PRESETS, Scene, SpecError
from .layers import LAYERS
from .fields import FIELDS
from .atlas import CHARSETS


def _parse_vars(args):
    out = {}
    if getattr(args, "vars", None):
        out.update(json.load(open(args.vars, encoding="utf-8")))
    for item in getattr(args, "var", None) or []:
        if "=" not in item:
            sys.exit(f"invalid --var '{item}', expected KEY=VALUE")
        k, v = item.split("=", 1)
        out[k] = v
    return out or None


def _scene(p, variables=None, aspect=None):
    try:
        return Scene.from_file(p, variables=variables, size_override=aspect)
    except (SpecError, KeyError, ValueError) as e:
        sys.exit(f"spec error: {e}")


def spec_from_changelog(changelog_path, title="NEW RELEASE", version="", palette="terminal"):
    """Build a release-teaser scene spec dict from a Markdown changelog."""
    txt = open(changelog_path, encoding="utf-8").read()
    ver = version
    bullets = []
    for line in txt.splitlines():
        s = line.strip()
        if not ver and s.startswith("## "):
            ver = s[3:].strip()
        elif s.startswith(("- ", "* ")) and len(bullets) < 4:
            bullets.append(s[2:].strip()[:54])
    ver = ver or "v0.1.0"
    if not bullets:
        bullets = ["New release available"]
    return {
        "size": [1080, 1350], "fps": 30, "duration": 5.0, "palette": palette, "cell": [8, 12],
        "beats": {"bpm": 120},
        "layers": [
            {"type": "field", "kind": "plasma", "tone": "secondary", "rect": [0, 0, "100%", "100%"], "opacity": 0.28},
            {"type": "big_text", "text": f"{title}\n{ver}", "size": 150, "rect": [60, 70, 960, 420], "reveal": {"type": "decode", "dur": 1.1}},
            {"type": "box", "rect": {"kf": [[0.2, [60, 70, 40, 40]], [1.1, [54, 64, 972, 430]]], "ease": "out_cubic"}, "label": ver},
            {"type": "panel", "rect": [60, 540, 960, 580], "switch": "beat/2",
             "items": [{"title": "WHAT'S NEW", "label": f"ITEM {i + 1}", "tone": "accent" if i % 2 == 0 else "secondary",
                        "field": "waves" if i % 2 == 0 else "radial", "lines": [b]} for i, b in enumerate(bullets)]},
            {"type": "effect", "kind": "beat_flash", "strength": 0.16},
            {"type": "effect", "kind": "scanlines", "strength": 0.10},
        ],
    }


def run_batch(template_path, data_path, out_dir, ext="mp4", progress=False):
    """Render one video per row in a JSON list or CSV file -> list of output paths."""
    from .render import render_video
    os.makedirs(out_dir, exist_ok=True)
    if data_path.lower().endswith(".csv"):
        with open(data_path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    else:
        rows = json.load(open(data_path, encoding="utf-8"))
    outputs = []
    for i, row in enumerate(rows, 1):
        name = re.sub(r"[^A-Za-z0-9._-]+", "_", str(row.get("id") or f"{i:03d}"))
        out = os.path.join(out_dir, f"{name}.{ext.lstrip('.')}")
        sc = Scene.from_file(template_path, variables=row)
        render_video(sc, out, progress=progress)
        outputs.append(out)
    return outputs


def build_schema():
    """Return a JSON Schema dict for glyphmotion scene specs."""
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "glyphmotion scene spec",
        "type": "object",
        "required": ["layers"],
        "properties": {
            "$schema": {"type": "string"},
            "size": {"type": "array", "items": {"type": "integer", "minimum": 1}, "minItems": 2, "maxItems": 2, "default": [1080, 1350]},
            "fps": {"type": "integer", "minimum": 1, "default": 30},
            "duration": {"type": "number", "exclusiveMinimum": 0, "default": 5.0},
            "palette": {"oneOf": [{"type": "string", "enum": list(palettes.PRESETS)}, {"type": "object"}]},
            "cell": {"type": "array", "items": {"type": "integer", "minimum": 2}, "minItems": 2, "maxItems": 2, "default": [8, 12]},
            "audio": {"type": "string"},
            "beats": {"type": "object"},
            "background": {"type": "object"},
            "layers": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["type"],
                    "properties": {
                        "type": {"type": "string", "enum": list(LAYERS)},
                        "start": {"type": "number"},
                        "end": {"type": "number"},
                        "opacity": {},
                        "rect": {},
                        "tone": {"type": "string"},
                        "charset": {"type": "string"},
                        "font": {"type": "string"},
                    },
                },
            },
        },
    }


def watch_once(spec_path, out_path, t=0.0, sheet=False, n=12):
    """Validate and render a single still or contact sheet; return (ok, message)."""
    from .render import contact_sheet, render_still
    try:
        sc = Scene.from_file(spec_path)
    except Exception as e:
        return False, f"spec error: {e}"
    if sheet:
        ts = [sc.duration * (i + 0.5) / n for i in range(n)]
        contact_sheet(sc, ts, out_path)
    else:
        render_still(sc, t, out_path)
    return True, f"rendered -> {out_path}"


def _add_common_spec_flags(p):
    p.add_argument("--var", action="append", default=[], help="template variable KEY=VALUE (repeatable)")
    p.add_argument("--vars", help="JSON file of template variables")
    p.add_argument("--aspect", choices=list(SIZE_PRESETS), help="override canvas aspect ratio")


def main(argv=None):
    ap = argparse.ArgumentParser("glyphmotion", description="ASCII design language -> video")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render", help="render spec.json to MP4, GIF, or WebP"); r.add_argument("spec"); r.add_argument("-o", "--out", default="out.mp4")
    r.add_argument("--audio"); r.add_argument("--crf", type=int, default=16); r.add_argument("--preset", default="medium")
    _add_common_spec_flags(r)
    s = sub.add_parser("still", help="render one frame to PNG"); s.add_argument("spec"); s.add_argument("-t", type=float, default=0.0); s.add_argument("-o", "--out", default="still.png")
    _add_common_spec_flags(s)
    c = sub.add_parser("sheet", help="contact sheet for QA"); c.add_argument("spec"); c.add_argument("-n", type=int, default=12); c.add_argument("-o", "--out", default="sheet.png")
    _add_common_spec_flags(c)
    b = sub.add_parser("beats", help="analyse audio beats -> JSON"); b.add_argument("audio"); b.add_argument("-o", "--out")
    v = sub.add_parser("validate", help="check a spec"); v.add_argument("spec")
    _add_common_spec_flags(v)
    bt = sub.add_parser("batch", help="render a template spec across rows in JSON/CSV"); bt.add_argument("template"); bt.add_argument("data"); bt.add_argument("-o", "--out", default="batch_out"); bt.add_argument("--ext", default="mp4")
    fc = sub.add_parser("from-changelog", help="generate release teaser spec from CHANGELOG.md"); fc.add_argument("changelog"); fc.add_argument("-o", "--out", default="release_spec.json"); fc.add_argument("--title", default="NEW RELEASE"); fc.add_argument("--ver", default=""); fc.add_argument("--palette", default="terminal")
    st = sub.add_parser("studio", help="launch local web preview studio"); st.add_argument("spec", nargs="?"); st.add_argument("--port", type=int, default=8765); st.add_argument("--no-browser", action="store_true")
    sub.add_parser("mcp", help="run stdio MCP server for AI clients")
    w = sub.add_parser("watch", help="watch spec.json and re-render preview PNG on save")
    w.add_argument("spec"); w.add_argument("-o", "--out", default="preview.png")
    w.add_argument("-t", type=float, default=0.0); w.add_argument("--sheet", action="store_true")
    w.add_argument("-n", type=int, default=12); w.add_argument("--interval", type=float, default=0.5)
    sc_cmd = sub.add_parser("schema", help="print JSON Schema for scene specs"); sc_cmd.add_argument("-o", "--out")
    sub.add_parser("layers", help="list layer types and their params (for AI authors)")
    sub.add_parser("doctor", help="check ffmpeg, fonts")
    a = ap.parse_args(argv)
    if a.cmd == "render":
        from .render import render_video
        render_video(_scene(a.spec, _parse_vars(a), a.aspect), a.out, a.audio, a.crf, a.preset)
    elif a.cmd == "still":
        from .render import render_still
        render_still(_scene(a.spec, _parse_vars(a), a.aspect), a.t, a.out); print(a.out)
    elif a.cmd == "sheet":
        from .render import contact_sheet
        sc = _scene(a.spec, _parse_vars(a), a.aspect); ts = [sc.duration * (i + .5) / a.n for i in range(a.n)]
        contact_sheet(sc, ts, a.out); print(a.out)
    elif a.cmd == "beats":
        from .audio import analyze
        res = analyze(a.audio); txt = json.dumps(res, indent=1)
        (open(a.out, "w").write(txt) if a.out else print(txt))
    elif a.cmd == "validate":
        sc = _scene(a.spec, _parse_vars(a), a.aspect); print(f"ok: {sc.w}x{sc.h} @{sc.fps}fps, {sc.duration}s, {len(sc.layers)} layers, palette={sc.pal.name}")
    elif a.cmd == "batch":
        outs = run_batch(a.template, a.data, a.out, a.ext, progress=True)
        print(f"rendered {len(outs)} files -> {a.out}")
    elif a.cmd == "from-changelog":
        sp = spec_from_changelog(a.changelog, a.title, a.ver, a.palette)
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(sp, f, indent=2)
        print(a.out)
    elif a.cmd == "studio":
        from .studio import serve
        serve(a.spec, a.port, not a.no_browser)
    elif a.cmd == "mcp":
        from .mcp import serve_stdio
        serve_stdio()
    elif a.cmd == "watch":
        last = None
        print(f"watching {a.spec} -> {a.out} (Ctrl+C to stop)")
        try:
            while True:
                mt = os.stat(a.spec).st_mtime
                if mt != last:
                    last = mt
                    _, msg = watch_once(a.spec, a.out, a.t, a.sheet, a.n)
                    print(msg, flush=True)
                time.sleep(a.interval)
        except KeyboardInterrupt:
            pass
    elif a.cmd == "schema":
        txt = json.dumps(build_schema(), indent=2)
        (open(a.out, "w", encoding="utf-8").write(txt + "\n") if a.out else print(txt))
    elif a.cmd == "layers":
        print("palettes:", ", ".join(palettes.PRESETS)); print("fields  :", ", ".join(FIELDS)); print("charsets:", ", ".join(CHARSETS), "\n")
        for name, L in LAYERS.items():
            print(f"[{name}] {L.DOC}")
            for k, d in {**L.PARAMS}.items(): print(f"   {k:12s} {d}")
            print()
        print("common:"); [print(f"   {k:12s} {d}") for k, d in next(iter(LAYERS.values())).COMMON.items()]
    elif a.cmd == "doctor":
        import shutil
        print("ffmpeg:", shutil.which("ffmpeg") or "MISSING (needed for MP4/audio)")
        for k in ("mono-bold", "sans-bold"): print(f"font {k}:", fonts.find(k) or "not found (Pillow default will be used)")


if __name__ == "__main__":
    main()
