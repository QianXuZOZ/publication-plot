# Office-compatible SVG text

Office behavior reported for this workflow includes trouble with CSS fallback family lists and with the `SimSun` alias. A Chinese family at the start of a mixed-script fallback list was also reported to affect Latin glyphs. The serializer therefore assigns one family to each safe contiguous script run while leaving matplotlib's internal font stack unchanged. This describes the reported compatibility issue; it is not a claim of Word or PowerPoint validation.

The XML attribute itself uses normal quotes, for example `font-family="宋体"`. The value contains one family name, without nested CSS quote characters or a fallback list.

## Export behavior

Python figures use Office-compatible SVG family names by default through
`Config(svg_office_compatible=True)`. `export_figure` post-processes only SVG output.
PNG and PDF rendering is unchanged. Set `svg_office_compatible=False` when a raw
matplotlib SVG is needed.

The serializer keeps matplotlib's internal font stack, normally
`['Times New Roman', 'SimSun']`, so matplotlib can locate the configured font files.
For SVG family declarations, it can request the single Windows-localized CJK name
`宋体` and the single Latin name `Times New Roman`. These names are serialized as
single family values without extra quote characters inside the value. Using `宋体`
in the Office-facing SVG does not change the internal `SimSun` family used by
matplotlib.

For safe plain text that contains both CJK and Latin characters, the normalizer
splits contiguous script runs into `tspan` elements without inserting, deleting,
or reordering characters. It does not add `xml:lang`, change normal weight to bold,
or turn text into paths. It preserves custom font families and artists tagged
`gid='pubfig-preserve'`. It may update a safe homogeneous font declaration on
complex SVG text, but leaves unsafe structures unchanged and reports a warning.
Existing `tspan` trees, math text, and per-character coordinate arrays are not
flattened or rebuilt.

Han characters and Chinese full-width punctuation use `宋体`. Latin letters,
digits, spaces, ASCII punctuation, Greek letters, Unicode minus and common
scientific symbols use Times New Roman in default text. Combining marks stay
with their preceding run. Explicit non-default single fonts, including math
and symbol fonts, retain their original families. A configured custom Latin/CJK
pair is respected. No fallback font is installed or registered.

Font CSS is removed from normalized text elements in favor of independent
`font-family` attributes; other styling, including weight and italic, remains.
External font stylesheets, ambiguous CSS, unsupported scripts, text paths,
mixed per-character position arrays, text-length adjustments and complex text
direction are left unchanged with `SVGFontWarning` when they cannot be handled
safely. The return report identifies skipped text. A partially normalized SVG
still needs review; protected/custom text may retain its original declarations.

This is a serialization compatibility option. It does not bundle fonts into SVG; the recipient still needs the requested fonts installed. The generated SVGs are inspected structurally and paired with a Matplotlib-rendered PNG reference. No browser or Office rendering check is claimed.

## Generate the example artifacts

From the skill directory, run:

```shell
python examples/svg_office_demo.py
```

The script writes [the mixed-science figure](../docs/svg-office/mixed-science-office.png)
and its SVG and PDF exports into `docs/svg-office/`. It also writes a raw SVG from
the exact same Matplotlib figure, with only
`Config(svg_office_compatible=False)` changed. The raw and Office-compatible
SVG files are a direct comparison of serialization for the same artists; the
PNG preview is the matplotlib-rendered visual reference. The typography probe includes
Chinese and Latin units, Greek letters, a Unicode minus and scientific counts,
bold and italic text, rotation, math scripts, and an Arial sample protected by
`pubfig-preserve`.

Compare the Office-compatible and raw SVG family declarations in the generated
files. The PNG is the matplotlib-rendered visual reference for the same figure;
no browser rendering or Word/PowerPoint validation is claimed here.

For a manual Office check, insert the SVG using **Insert > Pictures** in Word or
PowerPoint. Inspect the inserted image at its final size for CJK and Latin glyphs,
minus signs, Greek symbols, math scripts, rotation, and weight. Keep the SVG as an
inserted picture while checking it; copy-and-paste and conversion to drawing shapes
exercise different paths.

To check editability, inspect the SVG XML for `<text>` and `<tspan>` nodes separately from `<path>` nodes. Python uses `svg.fonttype='none'`; this normalizer retains text nodes and does not outline text. Paths in the sample are ordinary vector graphics such as curves and axes, not converted glyphs.

The MATLAB R2024b sample export was measured at zero `<text>` nodes and 36 `<path>` nodes, with a warning that text was converted to outlines. That MATLAB export does not have editable SVG text in the measured case. `pubfigExport` only inspects and warns; it never rewrites the SVG or attempts to recover text from paths. Do not apply the Python editability statement to MATLAB output.

## Repair existing SVG files

The standard-library module can also normalize an SVG created elsewhere. Import
`normalize_svg_fonts` from `pubfig` or run the module directly:

```python
from pubfig import normalize_svg_fonts

report = normalize_svg_fonts(
    'figure.svg',
    output_path='figure-office.svg',
    latin_font='Times New Roman',
    cjk_font='SimSun',
    office_cjk_font='宋体',
)
```

The CLI requires an explicit write mode so input files are not overwritten by
default. Use `--in-place` to replace input SVG files or `--output-dir DIR` to
write copies elsewhere. Directory inputs expand to `*.svg`; add `--recursive`
to include subdirectories. For example:

```shell
python assets/python/svg_fonts.py figures --output-dir figures-office --recursive
python assets/python/svg_fonts.py figures/raw.svg --in-place
```

The CLI prints a report for each file and warnings for portions it could not
safely normalize. Inspect those warnings and review the resulting SVG before
using it in a manuscript.

## Verification recorded for this change

The Python regression suite passes 31 tests under Python 3.10.6, Matplotlib
3.10.9 and NumPy 2.2.6. The installed Times New Roman and SimSun font files
were available; missing-font fallback was exercised separately by a deliberate
test fixture. MATLAB R2024b passes all 11 test groups, including outlined-text
warnings and the paths-only control. The skill metadata validator also passes.

An XML comparison of the real mixed-science raw SVG and its normalized copy
retains the canvas attributes, all non-text graphics (12 paths), and all text
content. It normalizes 18 text roots, creates 8 script runs, and skips none.
Repeating the operation produces identical bytes. Regression fixtures cover
rotation, weight/italic, mixed legends, math scripts, positioned tspans,
custom fonts, protected objects, batch CLI, the opt-out switch and SVG-only
isolation from PNG/PDF/EPS/TIFF.

The PNG references were visually inspected. Browser, Inkscape, Word and
PowerPoint rendering were not tested in this change. SVG text nodes remain
editable in the file; an Office picture object is not itself a text editor,
and conversion to Office drawing shapes needs separate validation.

## Selective equation outlines

The font normalizer still never outlines text. The shared SVG exporter separately supports `svg_math_mode="text"` (data default), `"path"` (math-only), and `"all_path"`. Choose `math_fontset="stix"` independently of the ordinary Latin font. MathText renderer calls are outlined in path mode; prose in the same MathText call is also outlined, so use separate text artists for editable prose. The historical adapter in `svg_math.py` only processes explicitly positioned, marked Matplotlib equations; it does not infer math from generic tspans or replace missing fonts. TeX remains subject to Matplotlib's native renderer behavior.

## Opt-in Visio no-wrap

Set `Config(svg_visio_no_wrap=True)` **only on an explicit request** to prevent automatic line breaks. The default is False, including when Office SVG compatibility is enabled. After font and clip handling, `svg_nowrap.py` inserts U+2060 Word Joiner between characters of safe single-line Latin/Han labels, including unpositioned inline tspan font-run boundaries. It preserves coordinates, paths, font attributes, marked equations, explicit multiline text, protected subtrees, and complex text it cannot prove safe; it reports skipped objects and is idempotent. The option does not change source artists, PDF, PNG, or other formats. All-path SVG does not need this pass. Invisible characters can affect copy, search, ligatures or text measurement; inspect the target application.

Existing SVG: `python assets/python/svg_nowrap.py input.svg --output output_nowrap.svg`. Use `--in-place` only when explicitly replacing the input. The library API `normalize_svg_nowrap(svg_path, output_path=...)` returns inserted joiner and skipped-object counts. This is a compatibility workaround, not a guarantee for all Visio versions.
