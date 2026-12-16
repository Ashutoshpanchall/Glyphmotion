# The glyphmotion design language

A video in this language is built from seven ideas. Learn these and you can make any video in the style.

## 1. The cell
Every image is a grid of **cells** (`cell: [w,h]` px, default 8x12). One glyph per cell. Cell size is the *resolution dial*: `[4,6]` is photographic detail (faces, eyes), `[6,9]` is headline type, `[8,12]`-`[10,16]` is texture. Mix grids: coarse for mass, fine only where the eye should land (`image.detail`).

## 2. Density → glyph
Brightness becomes **density** (0 sparse … 1 dense). The atlas sorts glyphs by real ink coverage, so `.` `:` `+` `#` `@` form a true tonal ramp. A static 4x4 Bayer dither adds texture **without shimmering between frames** (temporal stability is a rule, not an option).

## 3. Tones, not colours
Colour comes from **tones**: 3-stop ramps (dark · mid · light). Dense glyphs take the dark stop, thin ones the light stop (reverse for glow palettes). Standard tones: `accent` (hero), `secondary` (echoes, depth), `neutral` (structure). Palettes set page `bg`, text `fg`, and a UI colour for chrome.
Polarity: **dark_on_light** (print/halftone) or **light_on_dark** (terminal glow).

## 4. Hierarchy: one hero, one texture, one accent
- Hero: ASCII headline or image. Highest density, finest cell.
- Texture: a `field` at low opacity with a `floor` so it's sparse.
- Accent: UI chrome (box + cursor), a panel, a crisp tag.
Everything else is whitespace.

## 5. Two typographies
- **ASCII type** (`big_text`): glyph mass follows letterforms; for hooks and titles.
- **Crisp type** (`text`): clean sans for small, readable text; tight tracking (-2 to -3 %).
Never set small text in ASCII; never put crisp text on a busy field.

## 6. UI chrome = the "work in progress" voice
Selection boxes with handles, a labelled cursor, click ripples: they say *someone is making this right now*. Use at the start (build the thing) and end (collapse it); remove for the hold.

## 7. Motion rhythm
- **Beat-locked switching**: panels change on `beat` or `beat/2`; `beat_flash` is a subliminal pulse.
- **Reveals**: `decode` (scramble→resolve) for tech, `typewriter` for terminals, `wipe` for editorial.
- **Stepped time**: `fps: 12` inside keyframes for hand-made energy; smooth `out_cubic` for polish.
- **Structure of a clip**: *enter (0-1 s) → build (1-2.5 s) → steady loop on the beat → collapse/exit → clean blank*, which also makes it loop.
- Stagger entrances 0.15-0.4 s. Never animate more than three things at the same instant.

## Do / Don't
| Do | Don't |
|---|---|
| Leave 40 %+ of the frame empty | Fill every cell |
| Keep text ≤ 3 lines | Paragraphs |
| Test with `glyphmotion sheet` | Trust one still |
| Use your own assets | Use logos/characters you don't own |
