# Scientific diagram review

Use the user's source drawing, model, algorithm, or written description as the semantic reference. A geometry validator and a visual preview can expose structural issues, but neither proves that the diagram is scientifically correct. Record unresolved semantics instead of filling gaps with plausible-looking details.

## Existing diagrams: audit, style, or repair

- **Read-only audit:** inspect the requested properties and report findings without altering the source. Separate visible geometry issues from questions about scientific meaning.
- **Style change:** update only the requested appearance. Preserve geometry, endpoints, branch structure, semantic colors, line widths, markers, and fonts unless specifically requested. Preserve the user's dimensions, language, and established style.
- **Repair:** change only the named defect, then compare the result with the supplied source or model. Do not create new connections, control rules, electrical behavior, equations, or state transitions to make the drawing look complete.

Do not route an existing scientific diagram through a data-figure style operation. For a Visio drawing or another source format the helper cannot edit, keep the operation read-only unless the user asks for a specific supported conversion. A report about one Visio file or version applies only to that case; it does not establish general Visio behavior.

## Topology and network diagrams

- Trace each connection from its intended source to destination. Check branch points, dangling ends, and labels against the supplied network model.
- A visual crossing does not imply an electrical junction. Mark a branch explicitly with a junction dot when the model says conductors connect; keep a crossing unjoined when it does not.
- Keep node types and connection meaning grounded in the source. Do not assume a standard symbol, direction of flow, or component behavior where none was given.

## Control diagrams and algorithm flows

- Trace each feedback path from its source through any summing point back to its destination. Preserve the supplied sign at each summation input.
- Keep power, signal, and event layers distinguishable when those roles are present. Black power and blue signal are configurable defaults, not universal semantics. Use an event highlight only when the event has a supplied meaning.
- Label a flow branch with its condition. When a loop returns to an earlier step, make the return destination clear and show which accepted state is carried forward when the source model specifies one. A rejected trial or retry must not silently advance the accepted state.
- If the source describes multiple event layers, a common time axis can show their differences. Distinguish reference changes and coordinate resets from physical-state changes only when the supplied model supports that distinction; do not assume physical continuity from the picture alone.

## Technical and electrical schematics

Preserve the supplied endpoint, branch, and symbol conventions. Check that wire crossings and explicit junctions match the source. Do not add a connection, control law, or electrical interpretation based only on a familiar-looking pattern.

## Phasor diagrams and vector mechanism schematics

- Verify 1:1 equal aspect ratio (`ax.set_aspect("equal")`) so phase angles, circular arcs, limit circles, and perpendicular/right-angle constructions are geometrically faithful.
- Check every vector junction at high zoom: shafts and arrowheads must connect strictly head-to-tail at mathematical vertices with zero floating gaps, and dashed vectors must use solid filled arrowheads rather than dashed arrow outlines.
- Verify mathematical rigor in every formula and legend item: italic physical variables, upright subscripts and units, consistent phasor overdots, and magnitude bars whenever equating a phasor to a scalar magnitude.
- Prefer direct geometric constructions (e.g., perpendicular foot + right-angle square for $90^\circ$ orthogonality, fine projection hairlines for reactive/resistive components) over cluttered parallel dotted rays that collide with main vectors.

## Anti-infographic journal readiness checklist

Before delivering any journal schematic or phasor diagram, confirm:

1. Pure white background with no outer rounded border, shaded card container, decorative in-figure title, or colored conclusion/callout box (narrative conclusions belong in the caption or body text).
2. Low-saturation print-safe palette paired with distinct line styles (solid vs. dashed vs. fine dash-dot) so all paths remain legible in grayscale printing.
3. Restrained weight hierarchy (`1.2–1.5 pt` main vectors/branches, `0.5–0.8 pt` auxiliary/dimension/boundary lines) and minimal vertex markers (small solid dot only for explicitly named points; no oversized white-haloed nodes).
4. Main geometry occupies ~75%–80% of the canvas; legend and parameter rows are borderless, unfilled, column-aligned, and free of asymmetric truncated dashes.
5. Every label clears shafts, axes, arcs, circles, and neighboring text in both the 600 dpi PNG and PDF preview.

## Toy examples and domain limits

Bundled examples use synthetic content and illustrate structure only. Do not reuse their states, equations, event rules, or dimensions as universal domain defaults. In particular, do not infer a particular paper's state count, formula, or font size from an example.
