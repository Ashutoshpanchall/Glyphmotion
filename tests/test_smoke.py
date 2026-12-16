import json, os, subprocess, numpy as np, pytest
from glyphmotion import Scene, atlas, raster, palettes, fields, motion, audio
EX = os.path.join(os.path.dirname(__file__), "..", "examples")
SPECS = sorted(f for f in os.listdir(EX) if f.endswith(".json"))


def test_atlas_monotonic():
    a = atlas.get((6, 10)); assert len(a.chars) > 10 and np.all(np.diff(a.cov) > 0)


def test_cells_to_rgba_shapes():
    d = fields.field("plasma", 0.3, 30, 40); rgb, al = raster.cells_to_rgba(d, palettes.get("terminal"), (6, 10))
    assert rgb.shape == (300, 240, 3) and al.shape == (300, 240) and 0 <= al.max() <= 1.0001


def test_keyframes_and_stepping():
    v = {"kf": [[0, 0], [1, 10]], "fps": 4}
    assert motion.resolve(v, 0.3) == pytest.approx(2.5) and motion.resolve(5, 3) == 5


def test_decode_is_deterministic():
    assert motion.decode("HELLO", .4, 1) == motion.decode("HELLO", .4, 1)


@pytest.mark.parametrize("name", SPECS)
def test_examples_render(name):
    sc = Scene.from_file(os.path.join(EX, name))
    for t in (0.1, sc.duration * .5, sc.duration - .05):
        f = sc.frame(t); assert f.shape == (sc.h, sc.w, 3) and f.dtype == np.uint8


def test_unknown_layer_gives_clear_error():
    with pytest.raises(ValueError, match="unknown type"):
        Scene({"layers": [{"type": "nope"}]})


def test_beat_analysis_on_click_track(tmp_path):
    sr = 22050; x = np.zeros(sr * 8, np.float32); per = 60 / 100
    for k in np.arange(0.2, 8, per):
        i = int(k * sr); x[i:i + 600] += np.sin(np.arange(600) * .1) * np.exp(-np.arange(600) / 120)
    p = tmp_path / "c.wav"
    import wave
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * 20000).astype(np.int16).tobytes())
    r = audio.analyze(str(p)); assert abs(r["bpm"] - 100) < 4
