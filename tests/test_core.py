import json, os, numpy as np, pytest
from glyphmotion import Scene, cli, motion, palettes
from glyphmotion.scene import SpecError
from glyphmotion.layers import LAYERS


def test_easings_endpoints_and_lerp():
    for name, fn in motion.EASE.items():
        if name != "hold":
            assert fn(0.0) == pytest.approx(0.0)
        assert fn(1.0) == pytest.approx(1.0)
    assert motion.lerp([0, 10], [10, 20], 0.5) == [5.0, 15.0]
    assert motion.typewriter("hello", 0.4) == "he"


def test_beats_grid():
    b = motion.Beats.from_bpm(120, offset=0.5, duration=4.0)
    assert b.index(0.4) == -1
    assert b.index(0.5) == 0
    assert b.phase(0.75) == pytest.approx(0.5)
    assert b.pulse(0.5) == pytest.approx(1.0)
    assert b.pulse(0.95) < 0.1


def test_palettes_custom_and_errors():
    p = palettes.get({"base": "terminal", "bg": "#101010"})
    assert p.bg == (16, 16, 16)
    assert palettes.color(p, "bg") == (16, 16, 16)
    assert palettes.color(p, "#00FF00") == (0, 255, 0)
    with pytest.raises(ValueError, match="unknown palette"):
        palettes.get("nonexistent-palette")


def test_scene_ignores_schema_and_validates_beats():
    sc = Scene({"$schema": "./schema.json", "size": [120, 80], "duration": 1.0, "layers": []})
    assert sc.frame(0.0).shape == (80, 120, 3)
    with pytest.raises(SpecError, match="beats"):
        Scene({"beats": {"from_audio": True}, "layers": []})


def test_group_layer_composites_and_offsets():
    base = Scene({
        "size": [120, 80], "duration": 1.0, "palette": "terminal",
        "layers": [{
            "type": "group", "opacity": 0.5, "offset": [10, 5],
            "layers": [{"type": "field", "kind": "solid", "rect": [10, 10, 40, 30]}],
        }],
    })
    f = base.frame(0.2)
    assert f.shape == (80, 120, 3)
    assert not np.array_equal(f[20:30, 25:35], f[0:10, 0:10])
    with pytest.raises(ValueError, match="unknown type"):
        Scene({"layers": [{"type": "group", "layers": [{"type": "bogus"}]}]})


def test_schema_matches_layers_and_presets():
    root_schema = os.path.join(os.path.dirname(__file__), "..", "schema.json")
    with open(root_schema, encoding="utf-8") as f:
        disk = json.load(f)
    built = cli.build_schema()
    assert disk == built
    assert set(built["properties"]["layers"]["items"]["properties"]["type"]["enum"]) == set(LAYERS)
    assert set(built["properties"]["palette"]["oneOf"][0]["enum"]) == set(palettes.PRESETS)


def test_watch_once_renders_and_handles_errors(tmp_path):
    spec = tmp_path / "spec.json"
    out = tmp_path / "preview.png"
    spec.write_text(json.dumps({"size": [80, 60], "duration": 1.0, "layers": []}), encoding="utf-8")
    ok, msg = cli.watch_once(str(spec), str(out))
    assert ok and out.exists() and "rendered" in msg

    spec.write_text("{bad json", encoding="utf-8")
    ok2, msg2 = cli.watch_once(str(spec), str(out))
    assert not ok2 and "spec error" in msg2


def test_audio_spectrum_and_reactive_layers(tmp_path):
    import wave
    from glyphmotion import audio
    sr = 22050
    t = np.arange(sr * 2, dtype=np.float32) / sr
    x = 0.6 * np.sin(2 * np.pi * 120 * t) + 0.3 * np.sin(2 * np.pi * 1500 * t)
    wav = tmp_path / "tone.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 20000).astype(np.int16).tobytes())
    sp = audio.spectrum(str(wav), n_bands=6, fps=15)
    assert sp.ndim == 2 and sp.shape[1] == 6 and 0.0 <= sp.min() and sp.max() <= 1.0

    sc = Scene({
        "size": [160, 120], "fps": 15, "duration": 2.0, "palette": "terminal",
        "audio": str(wav), "beats": {"bpm": 120},
        "layers": [
            {"type": "bars", "from_audio": True, "bands": 6, "rect": [10, 10, 140, 100], "start_beat": 1, "end_beat": 3},
            {"type": "effect", "kind": "beat_shake", "strength": 0.4},
            {"type": "effect", "kind": "beat_chromatic", "strength": 0.5},
            {"type": "effect", "kind": "beat_invert", "strength": 0.3},
        ],
    })
    assert sc.layers[0].start == pytest.approx(0.5)
    assert sc.layers[0].end == pytest.approx(1.5)
    f = sc.frame(0.5)
    assert f.shape == (120, 160, 3) and f.dtype == np.uint8
