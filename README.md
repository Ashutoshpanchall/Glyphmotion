<div align="center">

# glyphmotion

**A modular ASCII design language for motion graphics.**
Describe a video in JSON → get character-rendered MP4s, beat-synced to any audio.

[![CI](https://github.com/Ashutoshpanchall/Glyphmotion/actions/workflows/ci.yml/badge.svg)](https://github.com/Ashutoshpanchall/Glyphmotion/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/Ashutoshpanchall/Glyphmotion/blob/main/LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://github.com/Ashutoshpanchall/Glyphmotion/blob/main/pyproject.toml)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/Ashutoshpanchall/Glyphmotion/blob/main/CONTRIBUTING.md)

<p align="center">
  <img src="docs/media/01_title_card.gif" width="270" alt="Title card">
  <img src="docs/media/04_terminal_rain.gif" width="270" alt="Terminal rain">
  <img src="docs/media/02_product_launch.gif" width="270" alt="Product launch">
</p>

`pip install -e .` · `glyphmotion render examples/01_title_card.json -o hello.mp4`

</div>

---

## Six palettes, one layout

![Palette presets](docs/media/palettes.png)

Same title layout rendered with `magenta-teal`, `paper-mono`, `terminal`, `amber`, `blueprint` and `sunset`.

## What is this?

`glyphmotion` turns a small, declarative **scene spec** (JSON) into an ASCII-styled video — whether you write specs by hand, generate them from Python, or have an AI agent author them:

- **A design language, not a one-off animation.** Everything is made from a few composable primitives: glyph *cells*, *tones* (colour ramps), *fields* (procedural motion), *ASCII type*, *UI chrome* (selection boxes, cursors), *panels* that switch on the beat.
- **Hand-authored, scripted, or agent-driven.** Edit a template from `examples/`, build specs dynamically with `Scene(spec)` in Python, or point an agent at [`SKILL.md`](SKILL.md) to write and iterate on `spec.json`.
- **Any application.** Launch teasers, data stories, tutorials, social posts, lyric/quote cards, product explainers, music visualisers, retro-terminal intros, portrait remixes.
- **Deterministic and stable.** Static dithering + time-pure rendering: the same spec gives the same frames, and glyphs don't shimmer between frames.
- **Tiny dependency surface.** Python, NumPy, Pillow, and `ffmpeg` on PATH.

## Quick start

```bash
git clone https://github.com/Ashutoshpanchall/Glyphmotion && cd Glyphmotion
pip install -e .
glyphmotion doctor                                   # checks ffmpeg + fonts
glyphmotion render examples/01_title_card.json -o hello.mp4
glyphmotion sheet  examples/02_product_launch.json   # contact sheet PNG for QA
glyphmotion layers                                   # every layer type + its params (AI-readable)
```

Render with audio and let the beats drive the motion:

```jsonc
{ "audio": "track.m4a", "beats": { "from_audio": true }, "layers": [ ... ] }
```

`.m4a/.aac` audio is **stream-copied** (no re-encode, no speed or pitch change). Other formats are encoded to AAC.

## The 60-second mental model

```
spec.json ──► Scene ──► layers (drawn in order) ──► frame(t) ──► ffmpeg ──► MP4
                 │
                 ├─ palette   bg / fg / ui + tones (dark·mid·light ramps)
                 ├─ cell      glyph size in px, e.g. [8,12]  (smaller = finer detail)
                 └─ beats     bpm grid or analysed from audio
```

```jsonc
{
  "size": [1080, 1350], "fps": 30, "duration": 5,
  "palette": "magenta-teal", "cell": [8, 12],
  "beats": { "bpm": 96 },
  "layers": [
    { "type": "field",    "kind": "plasma", "tone": "secondary", "rect": [0, 560, "100%", 790], "opacity": 0.35 },
    { "type": "big_text", "text": "ONE IDEA.\nMANY\nFORMS.", "size": 210, "rect": [60, 70, 960, 560],
      "reveal": { "type": "decode", "dur": 1.2 } },
    { "type": "box",      "rect": { "kf": [[0.2,[60,70,40,40]], [1.3,[60,70,960,540]]], "ease": "out_cubic" }, "label": "TITLE" },
    { "type": "cursor",   "x": { "kf": [[0.2,90],[1.3,1010]] }, "y": { "kf": [[0.2,110],[1.3,600]] }, "label": "you", "clicks": [1.3] }
  ]
}
```

## Layer catalogue

| Layer | What it is | Typical use |
|---|---|---|
| `field` | Procedural ASCII motion: `plasma waves radial rain noise scan gradient solid` | Backgrounds, texture, energy |
| `image` | Any picture → character raster. Cut-out, nested fine-grid `detail` regions, `repeat` echoes (scaled/mirrored/re-toned) | Portraits, product shots, logos you own |
| `big_text` | Headline type rendered *as ASCII* | Titles, hooks |
| `text` | Crisp typography | Tags, captions, subtitles |
| `box` | Design-tool selection box with handles + label chip | "Being edited" feel, focus callouts |
| `cursor` | Cursor with name tag + click ripples | Choreography, tutorials |
| `panel` | Rounded card with an ASCII field; cycles `items` on the beat | Model/product/feature switchers |
| `bars` | ASCII bar chart that grows in, or reacts to live audio (`from_audio: true`) | Benchmarks, data stories, audio equalizers |
| `effect` | `scanlines vignette grain beat_flash beat_shake beat_invert beat_chromatic` | Finishing, beat-synced pulses |
| `code` | Syntax/diff-aware code card with line numbers, highlights, and reveals | Code tutorials, PR/release demos |
| `terminal` | Terminal window with typed command and sequential output lines | CLI walkthroughs, devtool launches |
| `captions` | Timed subtitles/lyrics from `.srt`/`.vtt` or inline `cues` | Voiceovers, lyric videos, explainers |
| `group` | Composite child `layers` with shared `opacity`, `offset`, `time_offset`, and `enter`/`exit` | Reusable sections, multi-layer choreography |

Palettes: `magenta-teal` (default), `paper-mono`, `terminal`, `amber`, `blueprint`, `sunset` — or define your own (see [docs/SPEC.md](docs/SPEC.md)).

## Motion vocabulary

- **Keyframes** anywhere a number is accepted: `{"kf": [[t, value], ...], "ease": "out_cubic", "fps": 12}`. Add `fps` for the stepped, hand-animated look.
- **Reveals**: `typewriter`, `decode` (scramble → resolve), `wipe`.
- **Enter/exit**: `fade`, `slide_up/down/left/right`.
- **Beat grid**: `panel` switches on `beat`, `beat/2`, or every N seconds; `beat_flash`, `beat_shake`, `beat_invert`, and `beat_chromatic` pulse on beats; layers accept `start_beat` / `end_beat`.

## Examples

| Spec | Shows |
|---|---|
| [`01_title_card.json`](examples/01_title_card.json) | ASCII headline with decode reveal, selection box + cursor |
| [`02_product_launch.json`](examples/02_product_launch.json) | Beat-switching panels, wipe reveal, grain |
| [`03_data_story.json`](examples/03_data_story.json) | Growing bar chart with labels |
| [`04_terminal_rain.json`](examples/04_terminal_rain.json) | Rain field, code charset, vignette + scanlines |
| [`05_portrait_remix.json`](examples/05_portrait_remix.json) | Image layer with cut-out, detail grid and echoes (uses the synthetic sample portrait) |

## Repository layout

```
glyphmotion/
├─ README.md                  you are here
├─ SKILL.md                   instructions for AI agents (drop into a skills folder)
├─ AGENTS.md                  pointer for coding agents
├─ docs/
│  ├─ DESIGN_LANGUAGE.md      the principles: cells, tones, density, typography, motion, chrome
│  ├─ SPEC.md                 full scene-spec reference
│  └─ RECIPES.md              prompt → spec patterns for common video types
├─ src/glyphmotion/           atlas · raster · fields · motion · layers · scene · render · audio · cli
├─ examples/                  5 runnable specs + asset generator
├─ docs/media/                README GIFs and palette sheet
├─ tests/                     pytest smoke tests
└─ skills/glyphmotion/SKILL.md  same skill, packaged for skill loaders
```

## How to use it

### By hand or from Python

1. Pick a starting spec in [`examples/`](examples/) and read [`docs/SPEC.md`](docs/SPEC.md) and [`docs/RECIPES.md`](docs/RECIPES.md) for available layers, palettes, and motion options.
2. Edit the JSON (or generate a spec dict in Python and pass it to `Scene(spec)` + `render_video(scene, "out.mp4")`).
3. Preview fast with `glyphmotion still spec.json -t 1.5`, `glyphmotion sheet spec.json`, `glyphmotion watch spec.json`, or the web UI (`glyphmotion studio spec.json`), validate with `glyphmotion validate spec.json`, generate editor autocomplete with `glyphmotion schema -o schema.json`, then render to MP4, GIF, or WebP with `glyphmotion render spec.json -o out.mp4` (or `out.gif`).
4. **Templates, batch & CI:** Parameterize specs with `{{key}}` (`--var KEY=VAL` / `--vars data.json`), batch-render CSV/JSON rows (`glyphmotion batch tpl.json rows.csv -o out/`), generate release teasers (`glyphmotion from-changelog CHANGELOG.md`), or use `uses: Ashutoshpanchall/Glyphmotion@main` in GitHub Actions ([`action.yml`](action.yml)).

### With an AI agent (or MCP)

1. Give the agent this repo (or just [`SKILL.md`](SKILL.md)), or connect it via **`glyphmotion mcp`** (stdio MCP server).
2. Prompt in plain language: *"Make a 6-second 4:5 teaser for my note-taking app, terminal palette, three feature cards switching on the beat, tagline 'THINK IN PLAIN TEXT'."*
3. The agent writes `spec.json`, runs `glyphmotion still/sheet` to inspect, fixes, then `glyphmotion render`.
4. `glyphmotion validate spec.json` and `glyphmotion layers` give the agent fast, machine-readable feedback.

## Brand and likeness note

glyphmotion ships **no logos, characters or brand artwork**. To feature a brand or a person, use your own assets via the `image` layer and make sure you have the rights. The design language itself (cells, tones, type, chrome) is generic and original.

## Extending

Add a layer type by subclassing `Layer` in `layers.py` (set `TYPE`, `DOC`, `PARAMS`, implement `draw`) and registering it in `LAYERS`. It instantly appears in `glyphmotion layers`. Add a field in `fields.py`, a palette in `palettes.py`, a charset in `atlas.py`.

## Roadmap

- Face/eye rigs and tracked head motion as an optional plugin
- Layer groups, masks and 3D-ish perspective transforms
- More fields (flow, fire, text-flow), Lottie-like path animation
- Web preview and a JSON Schema for spec validation in editors

## License

MIT — see [LICENSE](LICENSE).
