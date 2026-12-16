"""Motion vocabulary: easings, keyframes (optionally stepped), beat grids, text reveals."""
import math, hashlib
import numpy as np

EASE = {
    "linear": lambda x: x,
    "in_quad": lambda x: x * x,
    "out_quad": lambda x: 1 - (1 - x) ** 2,
    "in_out_quad": lambda x: 2 * x * x if x < .5 else 1 - (-2 * x + 2) ** 2 / 2,
    "out_cubic": lambda x: 1 - (1 - x) ** 3,
    "in_cubic": lambda x: x ** 3,
    "in_out_cubic": lambda x: 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2,
    "out_expo": lambda x: 1 if x >= 1 else 1 - 2 ** (-10 * x),
    "out_back": lambda x: 1 + 2.70158 * (x - 1) ** 3 + 1.70158 * (x - 1) ** 2,
    "hold": lambda x: 0.0 if x < 1 else 1.0,
}


def lerp(a, b, u):
    if isinstance(a, (list, tuple)):
        return [lerp(x, y, u) for x, y in zip(a, b)]
    return a + (b - a) * u


def resolve(v, t):
    """Evaluate an animatable property. Constants pass through; {'kf': [[t,v],...], 'ease': .., 'fps': 12}
    interpolates (fps quantises time for the stepped, hand-animated look)."""
    if isinstance(v, dict) and "kf" in v:
        kf = v["kf"]; ease = EASE[v.get("ease", "linear")]
        if v.get("fps"):
            t = math.floor(t * v["fps"] + 1e-6) / v["fps"]
        if t <= kf[0][0]:
            return kf[0][1]
        if t >= kf[-1][0]:
            return kf[-1][1]
        for (t0, a), (t1, b) in zip(kf, kf[1:]):
            if t0 <= t <= t1:
                u = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
                return lerp(a, b, ease(u))
    return v


class Beats:
    """Beat grid. times = beat instants (s). Use index(t), phase(t), pulse(t)."""
    def __init__(self, times=None, bpm=None):
        self.times = np.array(sorted(times or []), np.float64)
        self.bpm = bpm

    @classmethod
    def from_bpm(cls, bpm, offset=0.0, duration=30.0):
        p = 60.0 / bpm
        return cls(list(np.arange(offset, duration + p, p)), bpm)

    def index(self, t):
        return int(np.searchsorted(self.times, t, side="right") - 1) if len(self.times) else -1

    def phase(self, t):
        i = self.index(t)
        if i < 0 or i >= len(self.times) - 1:
            return 0.0
        return (t - self.times[i]) / (self.times[i + 1] - self.times[i])

    def pulse(self, t, decay=6.0):
        i = self.index(t)
        return 0.0 if i < 0 else float(math.exp(-decay * (t - self.times[i])))


def typewriter(text, p):
    return text[:int(len(text) * min(max(p, 0), 1) + 1e-6)]


def decode(text, p, seed=0, charset="01<>/\\{}[]#@%&*+=-"):
    """Scramble -> resolve left to right. Deterministic per (text, step)."""
    p = min(max(p, 0), 1)
    n = len(text); done = int(n * p)
    out = []
    step = int(p * 40)
    for i, c in enumerate(text):
        if i < done or c == " " or c == "\n":
            out.append(c)
        else:
            h = hashlib.md5(f"{seed}-{i}-{step}".encode()).digest()[0]
            out.append(charset[h % len(charset)])
    return "".join(out)
