# Scene spec reference

`glyphmotion layers` prints the live version of the per-layer tables; this file explains the shared rules.

## Top level
| key | default | meaning |
|---|---|---|
| `size` | `[1080,1350]` | `[w, h]` px or preset `"4:5"`, `"9:16"`, `"16:9"`, `"1:1"` |
| `fps` | 30 | |
| `duration` | 5 | seconds |
| `palette` | `magenta-teal` | preset name or object (below) |
| `cell` | `[8,12]` | default glyph cell |
| `audio` | none | path relative to the spec. `.m4a/.aac` is stream-copied |
| `beats` | none | `{ "bpm": 96, "offset": 0.2 }` or `{ "times": [..] }` or `{ "from_audio": true }` |
| `background` | palette bg | `{ "gradient": ["bg", "#E9E4D8"] }` (top→bottom; names or hex) |
| `layers` | [] | drawn first→last |

## Custom palette
```json
"palette": { "base": "terminal", "bg": "#0A0A12", "fg": "#FFD400", "ui": "#00E5FF",
             "tones": { "accent": ["#3A2A00", "#FFD400", "#FFF6C2"], "brand": ["#101040", "#4455FF", "#CCD3FF"] },
             "dark_on_light": false }
```
Tone names can be anything; layers pick them with `"tone": "brand"`.

## Common layer props
`type` (required) · `start`/`end` (s) · `start_beat`/`end_beat` (beat index) · `opacity` (0..1, animatable) · `enter`/`exit` `{type, dur, dist}` · `rect [x,y,w,h]` · `cell` · `tone` · `charset` · `font`.

- **Rects**: numbers are px; strings like `"100%"` are fractions of the canvas (not animatable). Animate with numeric `kf`.
- **Charsets**: `ascii` (default, richest), `code`, `minimal`, `binary`, `blocks`, `dots`, or any literal string.
- **Fonts**: `sans-bold`, `sans`, `mono-bold`, `mono`, or a font file path.

## Animatable values
```json
{ "kf": [[0, 0], [1.2, 100]], "ease": "out_cubic", "fps": 12 }
```
Values may be numbers or number lists (e.g. rect `[x,y,w,h]`). Eases: `linear in_quad out_quad in_out_quad in_cubic out_cubic in_out_cubic out_expo out_back hold`.

## Layer types
See README for the table; params per layer via `glyphmotion layers`. Highlights:

- `field`: `kind` (`plasma waves radial rain noise scan gradient solid`), `params`, `floor`, `contrast`, `wash`.
- `image`: `path`, `fit`, `cutout`, `detail`, `repeat`, `color_mode` (`tone|source`), `contrast`.
- `big_text` / `text`: `text`, `size`, `align`, `valign`, `tracking`, `reveal`.
- `box`: `rect`, `handles` (`corners|all|none`), `label`.
- `cursor`: `x`, `y`, `label`, `clicks`.
- `panel`: `items[]` of `{label,title,tone,field,params,lines}`, `switch`, `offset`.
- `bars`: `data[]`, `from_audio`, `bands`, `labels`, `grow`, `suffix`.
- `effect`: `kind` (`scanlines vignette grain beat_flash beat_shake beat_invert beat_chromatic`), `strength`, `decay`.
- `code`: `code` (or `lines`), `title`, `size`, `highlight_lines[]`, `line_numbers`, `reveal`.
- `terminal`: `prompt`, `command`, `output`, `title`, `size`, `type_dur`, `line_step`.
- `captions`: `path` (`.srt`/`.vtt`) or `cues[]`, `size`, `bg_pill`.
- `group`: `layers[]`, `offset`, `time_offset`.

## Errors
`glyphmotion validate spec.json` reports unknown layer types and bad beat setups with the list of valid choices.
