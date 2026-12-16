---
name: glyphmotion
description: Build ASCII-style motion-graphics videos from a prompt. Use when the user wants a video/teaser/title card/data story/social clip in an ASCII, terminal, halftone or character-rendered look, optionally synced to audio. Writes a JSON scene spec and renders it with the glyphmotion CLI.
---

# glyphmotion — ASCII design language for video

You turn a user's prompt into a **scene spec** (JSON), render it, inspect it, and iterate. You never hand-draw frames.

## Workflow
1. **Clarify only what's missing**: topic/text, aspect (default 1080x1350 4:5; use 1080x1920 for 9:16, 1920x1080 for 16:9), duration (default 5-8 s), audio (optional), palette mood, any image they own.
2. **Install/check**: `pip install -e .` then `glyphmotion doctor`. Run `glyphmotion layers` to see current layer types and params (source of truth).
3. **Audio?** `glyphmotion beats track.m4a` → bpm/beats. In the spec use `"audio": "track.m4a", "beats": {"from_audio": true}`. Keep the original audio untouched (m4a/aac is stream-copied).
4. **Write `spec.json`** using the composition rules below.
5. **Check**: `glyphmotion validate spec.json`, `glyphmotion sheet spec.json -o sheet.png` (look at it!), `glyphmotion still spec.json -t 2.0`. Fix overflow, low contrast, clutter.
6. **Render**: `glyphmotion render spec.json -o out.mp4`. Offer a smaller/compressed variant if they will post it (ffmpeg `-vf scale`, crf 26-28).
7. Deliver the MP4 and the spec; say how to tweak it.

## Composition rules (the design language)
- **One hero, one texture, one accent.** Hero = `big_text` or `image`. Texture = a `field` at opacity .25-.5 with `floor` .35-.5. Accent = `box`+`cursor`, a `panel`, or a `text` tag.
- **Layers draw in list order** (first = back). Typical order: background field → image/echoes → big_text → panels → text → box/cursor → effects.
- **Cell size is the detail dial.** Hero type/portraits: `[6,9]` (fine). Backgrounds/panels: `[8,12]`–`[10,16]`. Use `detail` regions at `[4,6]` for faces/logos you own.
- **Contrast**: dark_on_light palettes (`magenta-teal`, `paper-mono`) for editorial/pop; glow palettes (`terminal`, `amber`, `blueprint`, `sunset`) for tech/night. Never put a faint field under small text.
- **Text**: keep ≤ 3 lines of `big_text`, ≤ 6 words per line; `big_text` auto-shrinks to fit its rect, but pick rects with room. Use `text` (crisp) for anything small.
- **Motion rhythm**: reveal the hero in 0.8-1.4 s (`decode` or `wipe`), switch panels `beat/2`, add `beat_flash` at strength ≤ .08, stagger entrances by 0.15-0.4 s, end with a hold or a `exit` fade for loops.
- **Stepped look**: add `"fps": 12` inside keyframe objects for hand-animated motion.
- **UI chrome** (box+cursor) = "someone is editing this". Use for intros and tutorials; always end the box before the hold.
- **Safe areas**: keep key text 60 px from edges; for 9:16 keep it out of the bottom 250 px.

## Rules
- Use only assets the user supplied or generated here. **No official logos, mascots or characters**; if asked for a brand, use the brand name as text in an original style, or ask for a logo file they own.
- Only use a person's face if it is the user's own (or they confirm permission).
- Be honest about what is procedural vs captured.
- Prefer editing the spec over writing new Python. If a needed layer/field is missing, add it in `src/glyphmotion/layers.py` / `fields.py` (see README → Extending) and run `pytest`.

## Spec cheat-sheet
```json
{ "size":[1080,1350], "fps":30, "duration":6, "palette":"terminal", "cell":[8,12],
  "audio":"track.m4a", "beats":{"from_audio":true},
  "background":{"gradient":["bg","#E9E4D8"]},
  "layers":[ {"type":"field","kind":"rain"}, {"type":"big_text","text":"HELLO\nWORLD","size":220,"rect":[60,200,960,600],"reveal":{"type":"decode","dur":1}} ] }
```
Animatable value: `{"kf":[[0,0],[1,100]],"ease":"out_cubic","fps":12}`. Rects: px numbers or `"50%"` strings (percent strings are not animatable; use px in keyframes).
Full reference: `docs/SPEC.md`. Prompt→spec patterns: `docs/RECIPES.md`. Principles: `docs/DESIGN_LANGUAGE.md`.
