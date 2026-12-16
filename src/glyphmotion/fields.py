"""Procedural density fields: motion without any source image. f(t, gh, gw, **p) -> (gh,gw) in 0..1 (cell grid)."""
import numpy as np


def _grid(gh, gw):
    return np.mgrid[0:gh, 0:gw].astype(np.float32)


def plasma(t, gh, gw, scale=1.0, speed=1.0, **_):
    y, x = _grid(gh, gw)
    v = (np.sin(x * .15 * scale + t * speed) + np.sin(y * .2 * scale - t * .7 * speed)
         + np.sin((x + y) * .1 * scale + t * .5 * speed)
         + np.sin(np.hypot(x - gw / 2, y - gh / 2) * .18 * scale - t * speed))
    return (v + 4) / 8


def waves(t, gh, gw, scale=1.0, speed=1.0, **_):
    y, x = _grid(gh, gw)
    return .5 + .5 * np.sin(x * .12 * scale + np.sin(y * .15 * scale) * 2 - t * speed * 2)


def radial(t, gh, gw, scale=1.0, speed=1.0, cx=.5, cy=.5, **_):
    y, x = _grid(gh, gw)
    r = np.hypot(x - gw * cx, (y - gh * cy) * 0.6)
    return .5 + .5 * np.sin(r * .35 * scale - t * speed * 3)


def rain(t, gh, gw, speed=1.0, length=12, seed=0, **_):
    rng = np.random.default_rng(seed)
    sp = rng.uniform(.5, 1.5, gw) * 8 * speed
    off = rng.uniform(0, gh + length, gw)
    L = rng.integers(max(2, length // 2), length * 2, gw).astype(np.float32)
    head = (t * sp + off) % (gh + L)
    d = head[None, :] - np.arange(gh, dtype=np.float32)[:, None]
    return np.where((d >= 0) & (d < L), 1 - d / L, 0.0).astype(np.float32)


def noise(t, gh, gw, scale=1.0, speed=1.0, seed=0, **_):
    rng = np.random.default_rng(seed)
    y, x = _grid(gh, gw)
    v = 0
    for _i in range(5):
        a, b, ph = rng.uniform(-1, 1) * .25 * scale, rng.uniform(-1, 1) * .25 * scale, rng.uniform(0, 6.28)
        v = v + np.sin(x * a + y * b + ph + t * speed * rng.uniform(.3, 1.2))
    return (v + 5) / 10


def scan(t, gh, gw, speed=1.0, bars=4, **_):
    y, _x = _grid(gh, gw)
    return (.5 + .5 * np.sin((y / gh * bars - t * speed) * 6.283)) ** 3 * np.ones((1, gw), np.float32)


def gradient(t, gh, gw, direction="down", **_):
    y, x = _grid(gh, gw)
    return {"down": y / max(gh - 1, 1), "up": 1 - y / max(gh - 1, 1), "right": x / max(gw - 1, 1),
            "left": 1 - x / max(gw - 1, 1)}[direction]


def solid(t, gh, gw, level=1.0, **_):
    return np.full((gh, gw), level, np.float32)


FIELDS = dict(plasma=plasma, waves=waves, radial=radial, rain=rain, noise=noise, scan=scan,
              gradient=gradient, solid=solid)


def field(kind, t, gh, gw, **p):
    if kind not in FIELDS:
        raise ValueError(f"unknown field '{kind}'. choices: {', '.join(FIELDS)}")
    return np.clip(FIELDS[kind](t, gh, gw, **p), 0, 1).astype(np.float32)
