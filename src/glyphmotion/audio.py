"""Beat analysis with numpy only (ffmpeg decodes). Gives bpm, beat grid, onsets -> drives motion."""
import subprocess
import numpy as np


def decode(path, sr=22050):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32), sr


def onset_envelope(x, sr, hop=256, n=1024):
    if len(x) < n * 2:
        return np.zeros(1), sr / hop
    win = np.hanning(n).astype(np.float32); nf = 1 + (len(x) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(nf)[:, None]
    mag = np.abs(np.fft.rfft(x[idx] * win, axis=1))
    lm = np.log1p(30 * mag[:, :n // 8])               # emphasise low/mid bands (kick, snare)
    flux = np.maximum(np.diff(lm, axis=0, prepend=lm[:1]), 0).sum(1)
    flux = np.convolve(flux, np.ones(3) / 3, "same")
    return flux / (flux.max() + 1e-9), sr / hop


def onsets(env, fps_env, min_gap=0.12):
    thr = np.median(env) + 1.5 * np.median(np.abs(env - np.median(env))) + 0.08
    out, last = [], -9
    for i in range(1, len(env) - 1):
        if env[i] > thr and env[i] >= env[i - 1] and env[i] > env[i + 1] and (i - last) / fps_env > min_gap:
            out.append(i / fps_env); last = i
    return out


def tempo(env, fps_env, lo=60, hi=180):
    e = env - env.mean(); ac = np.correlate(e, e, "full")[len(e) - 1:]
    lags = np.arange(int(fps_env * 60 / hi), int(fps_env * 60 / lo) + 1)
    lags = lags[lags < len(ac)]
    if not len(lags):
        return 120.0
    best = lags[np.argmax(ac[lags])]
    return 60.0 * fps_env / best


def analyze(path):
    x, sr = decode(path); env, fe = onset_envelope(x, sr)
    bpm = tempo(env, fe); period = fe * 60.0 / bpm
    phases = np.arange(int(period))
    score = [env[int(p)::max(int(round(period)), 1)].sum() for p in phases] if period >= 1 else [0]
    offset = float(phases[int(np.argmax(score))] / fe)
    dur = len(x) / sr
    beats = list(np.arange(offset, dur, 60.0 / bpm))
    return {"bpm": round(float(bpm), 2), "offset": round(offset, 3), "duration": round(dur, 3),
            "onsets": [round(o, 3) for o in onsets(env, fe)], "beats": [round(b, 3) for b in beats]}


def spectrum(path, n_bands=8, fps=30, sr=22050, n_fft=1024):
    """Per-frame log-spaced frequency band energy (n_frames, n_bands) in 0..1."""
    x, sr = decode(path, sr)
    hop = max(1, int(round(sr / fps)))
    if len(x) < n_fft:
        return np.zeros((1, n_bands), np.float32)
    win = np.hanning(n_fft).astype(np.float32)
    nf = 1 + (len(x) - n_fft) // hop
    idx = np.arange(n_fft)[None, :] + hop * np.arange(nf)[:, None]
    mag = np.log1p(20.0 * np.abs(np.fft.rfft(x[idx] * win, axis=1)))
    edges = np.unique(np.geomspace(1, mag.shape[1], n_bands + 1).astype(int))
    while len(edges) <= n_bands:
        edges = np.linspace(1, mag.shape[1], n_bands + 1, dtype=int)
    bands = np.zeros((nf, n_bands), np.float32)
    for b in range(n_bands):
        lo, hi = edges[b], max(edges[b + 1], edges[b] + 1)
        bands[:, b] = mag[:, lo:hi].mean(axis=1)
    mx = float(np.percentile(bands, 99)) if bands.size else 1.0
    return np.clip(bands / (mx or 1.0), 0.0, 1.0)
