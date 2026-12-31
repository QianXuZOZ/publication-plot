# Academic Vector Style & Phasor Drafting Guide

Use this reference when creating or revising scientific schematics, engineering mechanism drawings, and 2D phasor diagrams for rigorous power-systems and engineering journals (such as IEEE Transactions, IET, *Automation of Electric Power Systems* / 《电力系统自动化》, and *Proceedings of the CSEE* / 《中国电机工程学报》).

The core goal is to **eliminate AI-generated infographic / PPT-card aesthetics** and produce crisp, restrained vector figures that look handcrafted in TikZ, MATLAB, or publication Matplotlib by a domain researcher.

## 1. Scientific Content & Geometric Exactness

- Preserve all physical meanings, phasor directions, angular relations, setting boundaries, operating parameters, named vertices, and shared endpoints from the source model or derivation.
- Never silently alter mathematical formulas, variable names, subscripts/superscripts, units, numerical values, or vector orientations.
- Use `ax.set_aspect("equal", adjustable="box")` (matched 1:1 data coordinates to figure aspect ratio) whenever angles, circular arcs, limit circles, or right-angle marks carry physical meaning; do not distort geometric relationships for aesthetics.
- All phasor arrows must connect **strictly head-to-tail** at exact geometric vertices — zero endpoint misalignment, zero floating tips, and zero unintended white gaps (`shrinkA`/`shrinkB` around bulky markers).
- If schematic angular amplification is used solely for legibility, state it concisely in the manuscript figure caption rather than embedding a decorative callout box inside the figure.

## 2. Visual Restraint (Anti-Infographic Discipline)

- Use a **pure white background** (`facecolor="white"`).
- **Strictly avoid**:
  - Outer rounded borders or shaded canvas containers (`#FAFBFD` rounded backdrops)
  - Card-style legend boxes, section divider rules, or decorative bold panel titles inside a single-panel diagram
  - Colored conclusion/explanation callout boxes (move explanatory takeaways to the figure caption or body text)
  - Drop shadows, gradients, 3D effects, hand-drawn wobble, cartoon icons, large color-filled circles/containers, and oversized white-haloed vertex markers
- Maintain clean, balanced whitespace; do not try to pack every corner of the canvas. Establish visual hierarchy through **position, line style, line weight, and consistent font sizing**, never through colored cards.

## 3. Print-Safe Low-Saturation Palette & B&W Line-Style Pairing

Prefer restrained, low-saturation colors paired with distinct line styles so every operating case remains unambiguously distinguishable in monochrome / grayscale printing:

| Semantic role (power / engineering schematics) | Recommended hex | Line style | Typical weight |
|---|---|---|---|
| Shared / primary measured vector (e.g., $\dot{U}_m$, pre-fault $\dot{I}_m^{(0)}$) | `#000000` (black) | Solid (`"-"`) | `1.35–1.45 pt` |
| Nominal / in-zone / primary branch path | `#28669A` (deep blue) | Solid (`"-"`) | `1.25–1.35 pt` |
| Fault / out-of-zone / drifted path | `#B34B47` (dark red) | Dashed `(0, (4.0, 2.0))` (or solid when contrasting with dashed control trajectory) | `1.30–1.40 pt` |
| Secondary control / reference trajectory (when 4th branch needed) | `#2A6F5B` (muted deep teal) | Dashed `(0, (4.0, 2.0))` | `1.25–1.35 pt` |
| Reference direction axis / primary auxiliary ray (e.g., $\dot{I}_m$, $-\Delta\dot{U}_m$) | `#333333` (charcoal) | Solid (`"-"`) | `0.80–0.90 pt` |
| Setting / operating boundary (e.g., Zone-1 line $m_{\mathrm{set1}}$, limit circle) | `#404040`–`#4D4D4D` | Fine dash-dot `(0, (6.0, 2.0, 1.2, 2.0))` or fine dashed `(0, (5.0, 2.2))` | `0.65–0.75 pt` |
| Dimension lines, extension hairlines, projections, angle arcs | `#595959` (mid-gray) | Solid or fine dotted `(0, (2.2, 1.6))` | `0.50–0.65 pt` |
| Coordinate crosshairs (when present) | `#B8B8B8` (light gray) | Solid (`"-"`) | `0.40–0.50 pt` |

Avoid large colored area fills (e.g., leave current-limit circles unfilled with `facecolor="none"`). Reserve saturated colors only when explicitly requested by the user or target venue.

## 4. Line Weights, Engineering Arrowheads & CAD Annotations

- **Weight hierarchy**: primary phasors `1.2–1.5 pt`; reference rays `0.8–0.9 pt`; boundaries and auxiliary/dimension lines `0.5–0.8 pt`.
- **Solid engineering arrowheads on dashed shafts**: Matplotlib's `FancyArrowPatch` applies `linestyle` to both the shaft and the arrowhead outline, producing sloppy dashed arrowheads. For phasors and engineering vectors, draw the shaft with `butt` caps terminating slightly inside the arrowhead base and attach a filled solid `Polygon` triangular tip (sleek ~3:1 to 3.5:1 aspect, `~5–6 pt` length, `~1.5–1.8 pt` half-width). This guarantees razor-sharp solid tips on dashed paths and exact mathematical tip placement.
- **Minimal vertex markers**: delete decorative circles, squares, and triangles at ordinary arrow junctions (where head-to-tail contact already defines the vertex). Mark only explicitly named geometric points (such as a shared endpoint $P$ or reference point $Q_0$) with a **small solid black dot** (radius ~`1.2–1.4 pt`, no thick white halo ring). Use a tiny solid vertex cap (radius ~`0.8 pt`) at the origin $O$ only to cleanly fuse converging vector tails.
- **Engineering dimensioning**: replace thick colored brackets or chunky callout arrows with fine gray extension/projection hairlines (`0.50–0.60 pt`), standard fine single- or double-headed dimension arrows (`0.60–0.65 pt`), crisp small right-angle squares for $90^\circ$ orthogonality, and clean circular `Arc` patches for phase angles.

## 5. Typography, Math Formatting & Layout Budget

- Follow the skill's font rules (`SimSun` for Chinese prose, `Times New Roman` for Latin/numerals/units, `STIX` outlined vector paths via `svg_math_mode="path"` in separate Text artists so Chinese prose never mixes with `$...$`).
- Enforce strict LaTeX/GB/IEEE mathematical conventions: italic physical variables ($U, I, Z, R, X, m, \theta$), upright descriptive subscripts and units ($Z_{\mathrm{L1}}, R_{\mathrm{f}1}, m_{\mathrm{set1}}, I_{\mathrm{N}}, \Omega$), phasor overdots ($\dot{U}_m, \dot{I}_m$), and magnitude bars when equating phasors to scalar values ($|\dot{I}_m^{(0)}|=0.80\,I_{\mathrm{N}}$, never $\dot{I}_m^{(0)}=0.80\,I_{\mathrm{N}}$).
- Keep font sizes uniform within each semantic tier (e.g., at `3.45 in` single-column width: `6.4–6.9 pt` primary phasor formulas, `5.8–6.2 pt` auxiliary annotations and legend titles, `5.7–5.8 pt` compact parameter lines). Ensure clear breathing room between every label and nearby shafts, axes, arcs, and circle boundaries.
- **Canvas allocation**: let the phasor/schematic geometry dominate **~75%–80%** of the drawing area.
- **Borderless legend & aligned parameters**: place a compact, borderless, unfilled academic legend in open whitespace (typically upper-right/right). Align multi-case parameter rows into crisp vertical columns (`m_1` over `m_2`, `R_{\mathrm{f}1}` over `R_{\mathrm{f}2}`, `|Z_{n1}|` over `|Z_{n2}|`). For dashed legend swatches, size the swatch length to an exact symmetric integer pattern — note Matplotlib multiplies dash tuples `(on, off)` by `linewidth`, so `2 * on + off` times `lw` (in points) gives two clean equal dashes.
- **Captions over embedded prose**: remove redundant in-figure titles and narrative conclusion boxes; place brief caveats or conclusions in the manuscript `\caption{...}` or surrounding text.

## 6. Reference Matplotlib Helpers (Exact Head-to-Tail Vectors)

When drawing custom phasor or vector schematics before passing `fig` to `export_diagram(...)`, use exact data-unit `Polygon` arrowheads on `ax.set_aspect("equal")` axes:

```python
import math
from matplotlib.patches import Polygon


def draw_phasor(ax, p0, p1, *, color="#000000", lw=1.35, ls="-",
                head_len=0.22, head_half_w=0.060,
                start_trim=0.0, tip_trim=0.0, zorder=6):
    """Draw an exact head-to-tail vector with solid triangular tip (works cleanly with dashed ls)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    dist = math.hypot(dx, dy)
    ux, uy = dx / dist, dy / dist
    nx, ny = -uy, ux

    sx, sy = p0[0] + start_trim * ux, p0[1] + start_trim * uy
    tx, ty = p1[0] - tip_trim * ux, p1[1] - tip_trim * uy
    bx, by = tx - head_len * 0.85 * ux, ty - head_len * 0.85 * uy

    ax.plot(
        [sx, bx], [sy, by],
        color=color, linewidth=lw, linestyle=ls,
        solid_capstyle="butt", dash_capstyle="butt", zorder=zorder,
    )
    hb_x, hb_y = tx - head_len * ux, ty - head_len * uy
    tri = Polygon(
        [(tx, ty),
         (hb_x + head_half_w * nx, hb_y + head_half_w * ny),
         (hb_x - head_half_w * nx, hb_y - head_half_w * ny)],
        closed=True, facecolor=color, edgecolor="none", zorder=zorder + 0.2,
    )
    ax.add_patch(tri)
    return tri
```
