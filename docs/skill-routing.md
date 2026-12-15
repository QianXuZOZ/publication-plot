# Two skills, one source repository

| Request | Skill | Preserved scientific structure |
| --- | --- | --- |
| Waveforms, parameter scans, frequency responses, statistical plots, scalar maps | `publication-plot` | Data arrays, coordinates, numerical computation, semantic color maps |
| Network topology, control blocks, algorithm flows, electrical/technical diagrams | `scientific-diagram` | Component positions, explicit endpoints, branches, signal direction, semantic styles |

Each skill is independently discoverable and installable from `skills/<name>`.
Automatic discovery is enabled by default. Choose based on the requested image
and operation, not merely on whether its source uses Matplotlib.

For existing diagrams first identify whether the task is an audit, appearance
change, local repair or complete redraw. Do not use data-curve recoloring for
diagram connections. For an already completed figure, both the data helper's
`restyle=False` and the diagram helper's pure export preserve artist styling and
the current canvas. A figure containing curves and a schematic can use both
workflows for the corresponding axes, followed by a single pure export.

`shared/` is the maintained source of SVG font processing, optional conservative
clip processing, export/provenance utilities, palette data and licenses.
`scripts/build_skills.py` materializes the required files inside each skill and
checks that the compatibility snapshot at the repository root is synchronized.
The repository root remains a legacy `publication-plot` entrypoint, not a third
skill. Prefer the two explicit subdirectories for new installations and avoid
installing two copies with the same skill name.

## Maintenance and packaging

1. Edit shared tools in `shared/`, the data skill in `skills/publication-plot/`,
   and the diagram skill in `skills/scientific-diagram/`.
2. Run `python scripts/build_skills.py --no-zip` before running tests.
3. Run the test runner and `python scripts/build_skills.py --check`.
4. Build the independent ZIPs with `python scripts/build_skills.py` and verify
   them with `python scripts/verify_packages.py dist`.

`python scripts/install_local.py dist` installs the verified packages locally.
Changed managed files are backed up outside the skills directory; unrelated
local files are retained. Use `--skill scientific-diagram` to install only that
skill, or `--skills-root` and `--backup-root` for explicit destinations.

Both packages carry their dependencies as local helper files; do not make an
installed skill import from a sibling installation or the checkout's `shared/`.
No fonts are distributed. Install the requested fonts separately and report
missing glyph/font fallbacks. Browser/Office/Visio acceptance remains a separate
check from XML structure and geometry invariants.

Both skills share the explicit `svg_visio_no_wrap=False` default. Only an explicit user request for preventing automatic text line breaks enables the SVG-only Word Joiner pass; generic Office/Visio compatibility does not imply it.
