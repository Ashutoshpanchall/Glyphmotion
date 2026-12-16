import argparse, json, os, sys
from . import __version__, palettes, fonts
from .scene import Scene, SpecError
from .layers import LAYERS
from .fields import FIELDS
from .atlas import CHARSETS


def _scene(p):
    try:
        return Scene.from_file(p)
    except (SpecError, KeyError, ValueError) as e:
        sys.exit(f"spec error: {e}")


def main(argv=None):
    ap = argparse.ArgumentParser("glyphmotion", description="ASCII design language -> video")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render", help="render spec.json to MP4"); r.add_argument("spec"); r.add_argument("-o", "--out", default="out.mp4")
    r.add_argument("--audio"); r.add_argument("--crf", type=int, default=16); r.add_argument("--preset", default="medium")
    s = sub.add_parser("still", help="render one frame to PNG"); s.add_argument("spec"); s.add_argument("-t", type=float, default=0.0); s.add_argument("-o", "--out", default="still.png")
    c = sub.add_parser("sheet", help="contact sheet for QA"); c.add_argument("spec"); c.add_argument("-n", type=int, default=12); c.add_argument("-o", "--out", default="sheet.png")
    b = sub.add_parser("beats", help="analyse audio beats -> JSON"); b.add_argument("audio"); b.add_argument("-o", "--out")
    v = sub.add_parser("validate", help="check a spec"); v.add_argument("spec")
    sub.add_parser("layers", help="list layer types and their params (for AI authors)")
    sub.add_parser("doctor", help="check ffmpeg, fonts")
    a = ap.parse_args(argv)
    if a.cmd == "render":
        from .render import render_video
        render_video(_scene(a.spec), a.out, a.audio, a.crf, a.preset)
    elif a.cmd == "still":
        from .render import render_still
        render_still(_scene(a.spec), a.t, a.out); print(a.out)
    elif a.cmd == "sheet":
        from .render import contact_sheet
        sc = _scene(a.spec); ts = [sc.duration * (i + .5) / a.n for i in range(a.n)]
        contact_sheet(sc, ts, a.out); print(a.out)
    elif a.cmd == "beats":
        from .audio import analyze
        res = analyze(a.audio); txt = json.dumps(res, indent=1)
        (open(a.out, "w").write(txt) if a.out else print(txt))
    elif a.cmd == "validate":
        sc = _scene(a.spec); print(f"ok: {sc.w}x{sc.h} @{sc.fps}fps, {sc.duration}s, {len(sc.layers)} layers, palette={sc.pal.name}")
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
