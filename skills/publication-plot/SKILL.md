---
name: publication-plot
description: Create, polish, validate, and export MATLAB or Python matplotlib scientific data plots for IEEE and MDPI manuscripts, including waveforms, parameter scans, frequency responses, statistical charts and scalar maps. Use for data-axis labels and units, bilingual typography, sizing, palettes and PDF/PNG/SVG/EPS/TIFF export. Preserve scientific data and computation. For control diagrams, network topology and algorithm flowcharts, prefer scientific-diagram when available.
---

# Publication Plot — MATLAB and Python

This skill owns scientific **data plots**. The independent `scientific-diagram`
skill owns topology, control blocks and algorithm diagrams. Both packages carry
their own copies of the shared SVG/export tools; neither requires the other to
be installed. Do not apply data-curve styling to semantic diagram connections.

## Defaults and explicit overrides

Default to **Chinese figures (`zh`)**, **Python/matplotlib**, **`ggsci-aaas` categorical colors**, and **SVG, PNG, PDF exports**. Proceed with these defaults without asking the user to choose a language, backend, or export format. An explicit choice for the current task overrides the corresponding default; English figures remain supported with `language="en"`.

Use the backend explicitly requested by the user or indicated by their input (`.m` → MATLAB; `.py`/matplotlib → Python). For a new plot without a backend choice, use Python/matplotlib; do not convert an existing MATLAB workflow without a reason. Honor user overrides and use this skill's bilingual typography when explicitly invoked alongside other figure skills.

## Shared label and typography contract

| Element | Chinese figure (`zh`) | English figure (`en`) |
| --- | --- | --- |
| Quantity label and supplied prose | Chinese, e.g. `时间`, `电流` | English, e.g. `Time`, `Current` |
| Label with unit | `时间/ms`, `电流/kA` | `Time (ms)`, `Current (kA)` |
| Font for Chinese glyphs | SimSun (宋体) | SimSun if Chinese is explicitly retained |
| Latin letters, numerals, units, ticks | Times New Roman | Times New Roman |

- Chinese labels use `/` with **no adjacent spaces**. English labels use **one space** before ASCII parentheses. Use the same convention for X/Y/Z labels and colorbar labels.
- English descriptive labels use **sentence case**: capitalize the initial letter, e.g. `Time (ms)`, `Current (kA)`, `Current density (A/m²)`. Do not apply title case to every word or lowercase the rest of the string. Preserve the supplied case of acronyms, scientific variable symbols/subscripts, math expressions and units (`RMS`, `t`, `$i_d$`, `kA`, `ms`). Apply this rule to axis and colorbar labels when creating, localizing or restyling descriptive labels.
- Units remain upright standard symbols, with correct case (`kA`, `kV`, `ms`, `Hz`, `MW`), in both languages. Do not turn them into Chinese words or italic variables. Keep scientific variable symbols and subscripts semantically correct; math may use italic variables and upright units.
- A dimensionless label without an explicit unit gets no trailing separator or empty parentheses. Preserve meaningful conventions such as `%` and `p.u.` when supplied.
- Localize titles, legend prose, and annotations consistently; retain identifiers, equations, acronyms, phase letters, and symbols where scientifically appropriate. Translate only known quantities; do not invent meanings or units. Missing semantics need clarification or a reported warning.
- Keep numerical tick text in Times New Roman. Mixed Chinese/Latin strings require glyph/run-specific fonts, not a single Chinese font for the entire string.
- Check installed fonts. If SimSun or Times New Roman is unavailable, report the missing font and the actual fallback. Do not silently claim the requested font was used. Prefer an installed Song-style Chinese fallback and an installed Times-compatible Latin fallback, and clearly report any substitution.
- Default MATLAB interpreter is `tex`; Python uses `text.usetex=False` with Times mathtext. Full LaTeX rendering is opt-in because it can override the chosen fonts and fail on Chinese. Check actual exported appearance when using formulas or mixed scripts.

## Panel labels / subfigure captions (子图标题)

For a new multi-panel figure or a requested caption-layout revision, resolve the
figure-level position from `language`. Explicit current-task position, font,
spacing and journal requirements win; do not silently change existing captions.

- **Chinese (`language="zh"`, default):** place each `(a) 子图说明` below its
  corresponding panel or panel group, horizontally centered (`ha="center"`).
  Put it **after** the X tick labels and X-axis title, not between them. Allow
  0.15–0.22 in of clear space below the X-axis title (or the lowest panel
  decoration when there is no X-axis title) and 0.22–0.30 in from the caption
  bottom to the next lower panel's top frame. Use the same text hierarchy,
  typically 9.0–9.5 pt, regular weight, SimSun + Times New Roman.
- **English (`language="en"`):** place each `(a) Fault location` above its
  panel, left-aligned at the outer upper-left frame, with 4–5 pt clearance.
  Use sentence case for descriptive prose; retain scientific symbols, acronym
  and unit case. Reserve a separate row above all top panel captions for any
  shared top legend. Only if compact placement is explicitly requested and
  the inner top-left is clear, use the bare `(a)` marker inside the panel.
- **Uniformity:** apply one placement convention throughout a figure unless
  mixed placement is explicitly requested. For a group, use the union of its
  member axes or the enclosing schematic region, not the whole figure.
  Never squeeze the space by overlapping labels, axes or neighboring groups;
  adjust margins, row heights or figure size within the user's constraints.
  When `svg_math_mode="path"` (diagram default), separate plain text (including
  Chinese and the panel marker) and pure MathText into independent Text
  artists, visually aligned as one caption. Avoid needless `$...$` in plain
  captions.

Use `assets/python/panel_captions.py` for new Matplotlib multi-panel captions.
Register all panels in one `add_panel_captions(fig, panels, language=cfg.language, ...)`
call after final styling and layout. The helper places measured text at 0.18 in
or 4.5 pt, checks alignment, margins, lower-row clearance (0.22–0.30 in) and conflicts;
the common exporter rechecks registered captions. Fix layout failures and
rebuild the caption set, rather than bypassing validation. For manual placement
(including MATLAB or other backends), check these same rules on the actual
final-size render; this geometry check is not automatic for arbitrary existing
text. See [the Python workflow](references/python-workflow.md) for usage, grouped panels, and explicit overrides.

## Choose publication settings

Honor explicit choices; otherwise use `ieee-column`, `ggsci-aaas`, vector SVG and PDF plus 600 dpi PNG, marker-free curves, white background, and grid off. Export all three formats (`svg`, `png`, `pdf`) for each figure by default. Profiles: `ieee-column`, `ieee-wide`, `mdpi-column`, `mdpi-wide`. Keep sizes in points at final publication dimensions.

### Recommend a palette before plotting

Before drawing, identify categorical versus scalar encoding, group count, background, meaningful scalar center/cyclic behavior, and any color-vision or print requirements. Recommend one concrete palette and briefly explain why it suits those characteristics. State the palette actually used; do not pause for approval. When no characteristics justify another choice, use `ggsci-aaas`. Honor explicit palette choices and preserve existing semantic color identities/maps during restyling. Read-only inspection and skill maintenance do not require plotting recommendations.

Use [references/palette-recommendations.md](references/palette-recommendations.md). Python's `recommend_palette(...)` returns a name, reason, kind and capacity note from explicit chart requirements without modifying a figure. A suitable non-default recommendation may be applied directly when the user has not selected a palette; explain the concrete reason. Do not claim universal colorblind safety or invent interpolated categories to accommodate excessive group counts.

The shared catalog includes **21 categorical palettes** and **8 continuous colormaps**. Keep the original `colorblind`, `vivid`, `muted`, `monochrome` unchanged. Added categorical families: `tol-*`, `ggsci-*`, `brewer-*`, `colorcet-glasbey`, and user-anchored `custom-glasbey`; continuous families: `crameri-*`, `colorcet-*`, `brewer-*`. `custom-glasbey` preserves the user's blue/orange/red/green anchors (`#0005E6`, `#FEA500`, `#F60507`, `#38A464`) and extends them to 12 colors from Glasbey. Read [references/palettes.md](references/palettes.md) for exact names, counts, source attribution, aliases, and usage.

Use categorical colors for independent curves/groups and continuous maps for ordered scalar fields. For new scalar plots, prefer `crameri-batlow` for sequential magnitude, `crameri-vik` for deviations around a meaningful center, and `crameri-romao` for cyclic quantities. Do not automatically recolor an existing heatmap, image, surface or scalar-colored scatter when applying figure style; apply a requested colormap explicitly. Do not interpolate categorical colors to fabricate extra groups or claim every journal-inspired/Glasbey palette is colorblind-safe. Preserve meaningful color identities across panels.

**Axis tick marks point inward by default**, for both major and minor ticks and both backends. Numerical tick labels remain outside the axes. Apply this to new plots and existing axes when styling; do not rely on a backend's default direction. Python: set `xtick.direction` and `ytick.direction` to `in` and use `ax.tick_params(axis="both", which="both", direction="in")`. MATLAB: set `TickDir='in'`. Do not enable extra tick sides or minor ticks solely to change their direction. Honor an explicit user override.

Group tunable parameters before figure creation: language, profile, palette, width/height, Chinese/Latin fonts, axes/title/label/legend/colorbar sizes, line widths, marker settings, and export resolution. Preserve the established configurable settings when revising existing scripts.

Read [references/style-spec.md](references/style-spec.md) for dimensions, palettes, MATLAB controls, and QA. For Python, also read [references/python-workflow.md](references/python-workflow.md).

## Protect scientific code

- Change only figure creation, plotting presentation, labels, legends, annotations, layout, style application, validation, and export. Preserve data loading, file I/O, constants, calculations, fitting, simulation, hardware control, algorithms, plot data arguments, and the order of scientific results.
- Preserve objects tagged `pubfig-preserve` in MATLAB or with `gid="pubfig-preserve"` in Python. Preserve semantic colors and data colormaps; do not recolor encoded scalar values as ordinary series.
- If plotting cannot be safely separated from computation, prepare the plotting patch and identify the boundary. Do not execute long simulations or unclear side effects to verify a cosmetic change; use an isolated synthetic plotting harness.

## MATLAB integration

Copy the helper `.m` files from `assets/matlab/`, `assets/palette-catalog.json`, and the `assets/palette-licenses/` notices into the target project's plotting-helper directory as needed. Put the catalog alongside copied helpers; the installed skill also supports its shared parent `assets/` location. Inspect local differences before merging updates and preserve local customizations. Add that directory to the path only where needed.

```matlab
language = 'zh';  % default; use 'en' when explicitly requested
cfg = pubfigConfig('ieee-column', 'ggsci-aaas', ...
    'Language', language, 'FontName', 'Times New Roman', ...
    'CjkFontName', 'SimSun', 'Interpreter', 'tex');
% Quantity and unit are explicit scientific inputs, not inferred by helpers.
xlabel(pubfigLabel('时间', 'ms', language));
ylabel(pubfigLabel('电流', 'kA', language));
pubfigApply(gcf, cfg);
report = pubfigValidate(gcf, cfg);
pubfigExport(gcf, fullfile('figures', 'figure-name'), cfg, ...
    ["svg", "png", "pdf"], mfilename('fullpath'));
```

The helper keeps configured semantic text sizes in manual mode and preserves tagged semantic text around axes/ruler styling. Use `pubfigLabel` with the already localized quantity name; it formats the separator and unit but does not translate prose.

## Python integration

Copy `assets/python/pubfig.py`, `figure_io.py`, `svg_fonts.py`, `svg_clips.py`, `svg_math.py`, `svg_nowrap.py`, `validate_svg.py`, `panel_captions.py`, and `svg_gate_manifest.json`, plus `assets/palette-catalog.json` and the `assets/palette-licenses/` notices into the project's plotting-helper directory as needed; preserve local customizations. Put the catalog alongside the copied helpers. Apply `publication_style(cfg)` before creating artists, then call `apply_style`, `validate`, and `export_figure` after setting labels. `format_label` applies the shared unit convention. Detailed runnable integration is in the Python reference.

`export_figure(..., restyle=False)` only exports the already styled figure and
applies configured SVG compatibility. It preserves canvas, background, fonts,
coordinates and artist styling. Existing calls default to `restyle=True` and
retain their data-plot behavior. `Config(svg_clip_mode="preserve")` is the default;
clip removal is opt-in and limited to provably safe cases in `auto` mode.

## Office-compatible SVG

Python SVG export uses Office-compatible font-family declarations by default. Matplotlib keeps its internal font stack (`Times New Roman`, `SimSun`); SVG output can use the localized CJK family name `宋体` and a single family name per safe text run. Only SVG is post-processed. Set `Config(svg_office_compatible=False)` to keep raw matplotlib SVG. See [references/svg-office.md](references/svg-office.md) for mixed-script behavior, limitations, manual Word/PowerPoint validation, and the standalone repair CLI.
## Verify and deliver

Validate typography, dimensions, labels/units, line visibility, and layout at final size. Inspect an exported preview when execution is available, including Chinese glyphs, upright Latin units, minus signs, superscripts, legends, and label clipping. Confirm requested files exist. Separate safe style repairs from semantic warnings; never fabricate scientific content to eliminate a warning. If the backend is unavailable, state that runtime/visual QA was not performed.

Whenever code generates an image, including a preview or regenerated output, immediately update a README in that image's directory with the generating code path and output image filename. Preserve manually written content and update existing entries without duplication. The bundled export helpers maintain their own provenance entries; supply the actual plotting script as generator when supported.

Report the selected backend/language, main plotting-only changes, output paths, and material unresolved warnings.

### SVG math portability

For formulas with hats, dots, superscripts or fractions, select `Config(svg_math_mode="path", math_fontset="stix")` to retain ordinary text and outline mathematical glyphs. The data helper keeps its existing `text` and `custom` defaults for backward compatibility. Separate plain prose and MathText artists when mixed text must remain editable.

### Explicit Visio no-wrap request

- Enable Visio text no-wrap only when the user explicitly requests 防换行 / no-wrap / preventing automatic line breaks. Keep `svg_visio_no_wrap=False` otherwise, even for an Office/Visio-compatible SVG. When explicitly requested set `svg_visio_no_wrap=True`; insert U+2060 Word Joiner only in safe editable single-line labels at SVG export, after font normalization. Do not insert invisible characters into source labels, PDF or PNG. Preserve marked equations, positioned text, explicit multiline labels and protected elements. Report skipped text and note that copy/search and target-app behavior can differ.

For an existing SVG, use the optional `assets/python/svg_nowrap.py` CLI with `--output` for a separate copy. See [Office SVG reference](references/svg-office.md).

## Mandatory SVG acceptance gate (shared version 1.4.0)

For every Python-generated SVG requested as a final deliverable, use the current, coherent helper bundle. Copy the entrypoint and all shared Python helpers together: `figure_io.py`, `svg_fonts.py`, `svg_clips.py`, `svg_math.py`, `svg_nowrap.py`, `validate_svg.py`, `panel_captions.py`, and `svg_gate_manifest.json`. Keep them in one directory. Run `python <helper-dir>/validate_svg.py --preflight <helper-dir>` before modifying a project's export code. If preflight fails, refresh the bundle; do not silently use old helpers.

Use the supplied export function, or call `figure_io.export_validated_svg` for the SVG stage of an existing project exporter; keep its other formats, metadata and caption logic. Do not deliver a raw `fig.savefig(..., format="svg")` result as a compliant SVG. The gate stages the SVG, records real Matplotlib text/math render events, applies the selected normalization, verifies the final XML and issues a matching SHA-256 receipt only on success. A failed attempt raises an exception, writes `<name>.svg.validation.failed.json` and does not overwrite an existing validated SVG. The failure marker blocks delivery until a successful re-export clears it.

Recheck every final SVG with `python <helper-dir>/validate_svg.py <image.svg> --profile PROFILE` (replace PROFILE as instructed below). Require exit code zero and status `pass`; retain `<image.svg>.validation.json` and the provenance README. Do not accept a missing, stale, modified, failed or policy-mismatched receipt. Fix the cause and re-export; do not delete a failure marker, alter a receipt, relax the policy or mark an unchecked file as compliant. Do not run the gate merely as an informational warning. For a user-requested nondefault policy, pass the corresponding explicit CLI flags (for example `--math-mode path --math-fontset stix`, `--no-wrap`, `--clip-mode auto` or `--raw-fonts`) and document why. A preexisting script setting alone is not user authorization for a less strict profile.

Read-only audits and legacy SVG repairs may produce a structural report but cannot create a render-event receipt for an already-rendered SVG. MATLAB/non-Matplotlib backends cannot obtain this Python renderer receipt unless the export workflow actually supports it. Preserve the requested backend, state this limitation, inspect the output, and do not claim gate PASS. If execution or a required check is unavailable, identify the blocker and do not deliver an unverified SVG as compliant.

A passing gate verifies renderer evidence, editable text/outlined math as selected, font declarations, vector policy, selected no-wrap policy and final file identity. It does not prove actual glyph installation, Office/Visio rendering, safe removal of every clip, geometry correctness or scientific correctness. Inspect previews and report unresolved warnings and target-application validation separately. U+2060 remains strictly opt-in.

Use `--profile data` for data plots. The data policy retains the existing default `svg_math_mode="text"`, `math_fontset="custom"`, Office font normalization enabled, clip preservation and no-wrap disabled. Images/scalar fields may legitimately contain raster objects. For hats, fractions and other complex formulas requiring Office-portable math, use `svg_math_mode="path"` and `math_fontset="stix"` with the corresponding CLI flags. Use the diagram profile for scientific diagrams rather than using the data policy to bypass its rules.
