# Contributing
1. `pip install -e .[dev]` · `pytest -q`
2. New layer: subclass `Layer` (set `TYPE`, `DOC`, `PARAMS`), register in `LAYERS`, add an example spec + a test that renders it.
3. New palette/field/charset: add to the matching module; keep outputs deterministic (no wall-clock randomness).
4. Do not add logos, characters, trademarks or personal photos.
