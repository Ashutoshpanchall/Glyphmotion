"""Frames -> files: MP4 (ffmpeg), stills, contact sheets."""
import subprocess, sys, os
import numpy as np
from PIL import Image


def render_still(scene, t, path):
    Image.fromarray(scene.frame(t)).save(path)


def contact_sheet(scene, times, path, cols=4, thumb_w=270):
    ims = []
    for t in times:
        im = Image.fromarray(scene.frame(t)); r = thumb_w / im.width
        ims.append(im.resize((thumb_w, int(im.height * r)), Image.LANCZOS))
    rows = (len(ims) + cols - 1) // cols; th = ims[0].height
    sheet = Image.new("RGB", (cols * thumb_w, rows * th), (255, 255, 255))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * thumb_w, (i // cols) * th))
    sheet.save(path)


def render_video(scene, out, audio=None, crf=16, preset="medium", progress=True):
    """Pipe frames to ffmpeg. Audio from the spec (or `audio=`) is stream-copied when already AAC (.m4a/.aac), else encoded AAC."""
    audio = audio or scene.audio
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{scene.w}x{scene.h}", "-r", str(scene.fps), "-i", "-"]
    if audio:
        cmd += ["-i", audio, "-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    if audio:
        cmd += ["-c:a", "copy" if os.path.splitext(audio)[1].lower() in (".m4a", ".aac") else "aac", "-shortest"]
    cmd += [out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = scene.n_frames
    try:
        for i in range(n):
            p.stdin.write(scene.frame(i / scene.fps).tobytes())
            if progress and i % 15 == 0:
                print(f"\rframe {i}/{n}", end="", file=sys.stderr)
        p.stdin.close()
    except BrokenPipeError:
        pass
    code = p.wait()
    if progress:
        print(f"\rdone {n} frames -> {out}", file=sys.stderr)
    if code:
        raise RuntimeError("ffmpeg failed")
