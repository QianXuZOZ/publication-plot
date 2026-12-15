# SVG clipping comparison

This explicit toy SVG contains one fully interior line and one line that crosses
the panel boundary. It is not a physical network or a claim of Visio acceptance.
Regenerate using `python examples/svg_clip_demo.py` from the skill directory.

`clip-auto.svg` removes the interior line's redundant clip and retains clipping
for the crossing line. `clip-remove.svg` deliberately shows the overflow caused
by explicit forced removal. Coordinates, line styles, text and clip definitions
are retained. Auto-mode support is a conservative subset: complex transforms,
stylesheets and unbounded geometry remain unchanged and are reported.

If optional Chrome/Chromium is available, the generator uses the same renderer and
144 dpi for all PNG previews and records pixel equality in `validation.json`.
The forced-removal image must also differ, confirming the renderer honors the
clip rather than silently ignoring it. PyMuPDF was not used for this check:
its SVG reader ignored the rectangle clip in this particular fixture.
These are SVG renderer checks, not Word or Visio import tests. Normal diagram
exports use 600 dpi; these comparison previews use an explicit lower resolution.

## Generated image provenance

<!-- pubfig:clip-raw.svg --> `clip-raw.svg` — generating code: `examples/svg_clip_demo.py`

<!-- svg-clips:clip-auto.svg --> `clip-auto.svg` — generating code: `shared/python/svg_clips.py`; source: `clip-raw.svg`; SVG clip normalization: `shared/python/svg_clips.py`

<!-- svg-clips:clip-remove.svg --> `clip-remove.svg` — generating code: `shared/python/svg_clips.py`; source: `clip-raw.svg`; SVG clip normalization: `shared/python/svg_clips.py`

<!-- pubfig:clip-auto.svg --> `clip-auto.svg` — generating code: `examples/svg_clip_demo.py`

<!-- pubfig:clip-remove.svg --> `clip-remove.svg` — generating code: `examples/svg_clip_demo.py`

<!-- pubfig:clip-raw.png --> `clip-raw.png` — generating code: `examples/svg_clip_demo.py`

<!-- pubfig:clip-auto.png --> `clip-auto.png` — generating code: `examples/svg_clip_demo.py`

<!-- pubfig:clip-remove.png --> `clip-remove.png` — generating code: `examples/svg_clip_demo.py`
