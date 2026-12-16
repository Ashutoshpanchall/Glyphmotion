# Recipes: prompt → spec

Each recipe = which layers to stack. Copy an example from `examples/` and swap text/palette.

| Prompt | Palette | Stack |
|---|---|---|
| "App launch teaser" | `paper-mono` / `magenta-teal` | `big_text` hook (wipe) → 2 `panel`s (`beat/2`, `offset` 0/1) → `text` tagline → `effect grain` |
| "Benchmark / data story" | `blueprint` | `text` title (typewriter) → `bars` (grow, stagger) → `effect scanlines` |
| "Developer / CLI promo" | `terminal` | `field rain` → `big_text` (decode) → `text` mono command (typewriter) → `vignette` |
| "Quote / lyric card" | `sunset` / `amber` | `field waves` (low opacity) → `big_text` quote (≤ 3 lines, wipe) → `text` attribution |
| "Personal / founder intro" | `magenta-teal` | `image` (own photo, `cutout`, `detail` on face, `repeat` echoes) → `big_text` → `box`+`cursor` intro → `text` tag |
| "Music visualiser" | any | audio + `beats.from_audio` → `field radial/scan` → `beat_flash` → `big_text` title |
| "Tutorial step" | `paper-mono` | `text` step number → `panel` (typed `lines`) → `box` on the key area → `cursor` clicks |
| "Event announcement" | `sunset` | `big_text` name → `text` date/venue → `field plasma` → `panel` for speakers |

## Patterns
**Loop-friendly clip** — hold the hero from 1.5 s to N-1 s, `exit: fade` on all layers over the last 0.5 s, nothing but background on the final frame.

**Beat-locked cards** — `{ "switch": "beat/2" }` on two panels with `offset` 0 and 1 so they never show the same item.

**Echo depth** — `image.repeat` with `scale .55-.7`, `tone: secondary`, `dx ±300`, one mirrored.

**Sparse texture** — `field` with `opacity .3`, `floor .45`, `charset: minimal`.

**Stepped energy** — put `"fps": 12` in keyframes of `box` and `cursor` only; keep everything else smooth.

**Vertical 9:16** — `size [1080,1920]`; scale `rect`s by 1.42 in y; keep captions above y=1650.

## QA checklist for agents
- `glyphmotion sheet` — text clipped? low contrast? crowded?
- Frame at t=0 and t=duration-1/fps should be calm (loop).
- Hero readable at phone size (view the sheet at 25 %).
- Audio: `ffprobe` shows the same audio codec as the source when `.m4a`.
