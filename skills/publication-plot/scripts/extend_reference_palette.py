"""Create the reference-seeded custom Glasbey palette manifest.

Usage:
    python scripts/extend_reference_palette.py

The frozen palette-catalog.json is the only color candidate input. This script
keeps the four fixed reference colors in order and greedily adds eight existing
Glasbey colors by maximizing their minimum CIE 1976 Delta E distance to the
colors already selected. It does not interpolate colors or alter the catalog.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np


ANCHORS = ("#0005E6", "#FEA500", "#F60507", "#38A464")
PALETTE_NAME = "colorcet-glasbey"
CUSTOM_NAME = "custom-glasbey"
ALIAS = "reference-glasbey"
N_ADDITIONAL = 8
MIN_WHITE_CONTRAST = 2.5
MIN_SRGB_HSV_SATURATION = 0.35

# User supplied clipboard image from which the four exact anchors were recorded.
SOURCE_IMAGE = {
    "filename": "codex-clipboard-07901964-c032-4bd1-bc4e-e4f99de38c8b.png",
    "sha256": "5217d1e58b751614e81ed52250ab9b263a1c7cf86e0bf82dae845cfc9a73f860",
}

# Linear-light sRGB to CIE XYZ (D65), with XYZ scaled so Y_n = 1.
# The D65 2-degree reference white and piecewise Lab function below follow the
# standard CIELAB conversion. Coefficients are the commonly used sRGB matrix.
XYZ_FROM_LINEAR_SRGB = np.array(
    [
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ],
    dtype=np.float64,
)
D65_WHITE_2_DEGREE = np.array([0.95047, 1.0, 1.08883], dtype=np.float64)
LAB_DELTA = 6.0 / 29.0
LAB_EPSILON = LAB_DELTA**3
LAB_KAPPA = 24389.0 / 27.0


def parse_rgb_hex(color: str) -> tuple[int, int, int]:
    """Parse a #RRGGBB string into integer sRGB channel values."""
    if not isinstance(color, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
        raise ValueError(f"Expected a #RRGGBB color, got {color!r}")
    return tuple(int(color[offset : offset + 2], 16) for offset in (1, 3, 5))


def rgb8_to_lab(colors: list[str] | tuple[str, ...]) -> np.ndarray:
    """Convert #RRGGBB colors to CIELAB under D65 / 2-degree observer."""
    srgb = np.asarray([parse_rgb_hex(color) for color in colors], dtype=np.float64) / 255.0
    linear_rgb = np.where(
        srgb <= 0.04045,
        srgb / 12.92,
        ((srgb + 0.055) / 1.055) ** 2.4,
    )
    xyz = linear_rgb @ XYZ_FROM_LINEAR_SRGB.T
    xyz_normalized = xyz / D65_WHITE_2_DEGREE
    f_xyz = np.where(
        xyz_normalized > LAB_EPSILON,
        np.cbrt(xyz_normalized),
        (LAB_KAPPA * xyz_normalized + 16.0) / 116.0,
    )
    fx, fy, fz = f_xyz[:, 0], f_xyz[:, 1], f_xyz[:, 2]
    return np.column_stack((116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz)))


def white_contrast_ratio(color: str) -> float:
    """Return WCAG relative-luminance contrast ratio against white."""
    srgb = np.asarray(parse_rgb_hex(color), dtype=np.float64) / 255.0
    linear_rgb = np.where(
        srgb <= 0.04045,
        srgb / 12.92,
        ((srgb + 0.055) / 1.055) ** 2.4,
    )
    relative_luminance = float(linear_rgb @ np.array([0.2126, 0.7152, 0.0722]))
    return 1.05 / (relative_luminance + 0.05)


def srgb_hsv_saturation(color: str) -> float:
    """Return HSV saturation from normalized, gamma-encoded sRGB channels."""
    r, g, b = np.asarray(parse_rgb_hex(color), dtype=np.float64) / 255.0
    maximum = max(r, g, b)
    minimum = min(r, g, b)
    return 0.0 if maximum == 0.0 else float((maximum - minimum) / maximum)


def load_glasbey(catalog_path: Path) -> tuple[dict, list[str]]:
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    if catalog.get("schema_version") != 1:
        raise ValueError(f"Unsupported catalog schema in {catalog_path}")
    entries = [entry for entry in catalog.get("categorical", []) if entry.get("name") == PALETTE_NAME]
    if len(entries) != 1:
        raise ValueError(f"Expected exactly one {PALETTE_NAME!r} palette in {catalog_path}")
    entry = entries[0]
    colors = entry.get("colors")
    if not isinstance(colors, list) or not colors:
        raise ValueError(f"The {PALETTE_NAME!r} palette has no color list")
    for color in colors:
        parse_rgb_hex(color)
    return entry, colors


def filtered_candidates(colors: list[str]) -> list[tuple[int, str]]:
    """Keep eligible colors in original catalog order, indexed from zero."""
    anchor_keys = {color.upper() for color in ANCHORS}
    seen: set[str] = set()
    candidates: list[tuple[int, str]] = []
    for index, color in enumerate(colors):
        normalized = color.upper()
        if normalized in anchor_keys or normalized in seen:
            continue
        seen.add(normalized)
        if white_contrast_ratio(normalized) < MIN_WHITE_CONTRAST:
            continue
        if srgb_hsv_saturation(normalized) < MIN_SRGB_HSV_SATURATION:
            continue
        candidates.append((index, normalized))
    return candidates


def select_additions(colors: list[str]) -> tuple[list[dict], int]:
    candidates = filtered_candidates(colors)
    if len(candidates) < N_ADDITIONAL:
        raise ValueError(
            f"Only {len(candidates)} Glasbey colors pass the filters; "
            f"{N_ADDITIONAL} are required"
        )

    selected_colors = list(ANCHORS)
    selected_lab = rgb8_to_lab(selected_colors)
    candidate_indices = np.asarray([index for index, _ in candidates], dtype=np.int64)
    candidate_colors = [color for _, color in candidates]
    candidate_lab = rgb8_to_lab(candidate_colors)
    available = np.ones(len(candidates), dtype=bool)
    steps: list[dict] = []

    for rank in range(1, N_ADDITIONAL + 1):
        differences = candidate_lab[:, None, :] - selected_lab[None, :, :]
        nearest_distances = np.sqrt(np.sum(differences * differences, axis=2)).min(axis=1)
        nearest_distances[~available] = -np.inf
        # np.argmax returns the first maximum, so exact ties follow catalog order.
        chosen_position = int(np.argmax(nearest_distances))
        catalog_index = int(candidate_indices[chosen_position])
        color = candidate_colors[chosen_position]
        score = float(nearest_distances[chosen_position])
        steps.append(
            {
                "rank": rank,
                "catalog_index_zero_based": catalog_index,
                "color": color,
                "minimum_delta_e76_to_prior_set": round(score, 9),
            }
        )
        selected_colors.append(color)
        selected_lab = np.vstack((selected_lab, candidate_lab[chosen_position]))
        available[chosen_position] = False

    return steps, len(candidates)


def build_manifest(catalog_path: Path) -> dict:
    source_entry, source_colors = load_glasbey(catalog_path)
    steps, eligible_count = select_additions(source_colors)
    colors = list(ANCHORS) + [step["color"] for step in steps]

    if len(colors) != 12 or len({color.upper() for color in colors}) != 12:
        raise ValueError("Generated palette must contain 12 unique colors")
    if colors[:4] != list(ANCHORS):
        raise ValueError("The first four colors must preserve the exact anchor order")
    source_by_index = {index: color.upper() for index, color in enumerate(source_colors)}
    for step in steps:
        if source_by_index.get(step["catalog_index_zero_based"]) != step["color"]:
            raise ValueError(f"Selected color is not at its recorded Glasbey index: {step}")
        if white_contrast_ratio(step["color"]) < MIN_WHITE_CONTRAST:
            raise ValueError(f"Selected color fails the contrast filter: {step['color']}")
        if srgb_hsv_saturation(step["color"]) < MIN_SRGB_HSV_SATURATION:
            raise ValueError(f"Selected color fails the saturation filter: {step['color']}")

    pool_digest = hashlib.sha256(
        json.dumps(source_colors, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    ).hexdigest()
    source_url = source_entry.get("source", "")
    source_family = source_entry.get("family", "")

    return {
        "schema_version": 1,
        "categorical": [
            {
                "name": CUSTOM_NAME,
                "colors": colors,
                "source": "User reference image + colorcet-glasbey frozen catalog",
                "family": "User reference / seeded Glasbey selection",
                "metadata": {
                    "source_image": SOURCE_IMAGE,
                    "candidate_pool": {
                        "catalog_file": catalog_path.name,
                        "palette_name": PALETTE_NAME,
                        "palette_family": source_family,
                        "palette_source": source_url,
                        "color_count": len(source_colors),
                        "ordered_colors_sha256": pool_digest,
                        "eligible_count_after_filters": eligible_count,
                    },
                    "selection": {
                        "algorithm": "Greedy farthest-point maximin; choose the eligible source color with the largest minimum distance to all colors already selected",
                        "color_space": "CIELAB, D65 illuminant, 2-degree observer",
                        "distance": "Euclidean CIE 1976 Delta E (Delta E 76) in Lab coordinates",
                        "anchor_colors_in_order": list(ANCHORS),
                        "added_candidate_steps": steps,
                        "candidate_filtering": {
                            "background": "#FFFFFF",
                            "minimum_wcag_contrast_ratio": MIN_WHITE_CONTRAST,
                            "contrast_calculation": "1.05 / (relative_luminance + 0.05), using linearized sRGB and WCAG relative-luminance weights 0.2126, 0.7152, 0.0722",
                            "minimum_hsv_saturation": MIN_SRGB_HSV_SATURATION,
                            "saturation_calculation": "(max(R,G,B) - min(R,G,B)) / max(R,G,B) on normalized gamma-encoded sRGB; zero when max is zero",
                            "excluded": "Anchor matches and duplicate RGB colors are excluded; duplicate source colors keep their first catalog occurrence",
                            "interpolation": "None; additions are exact colors from the frozen Glasbey pool",
                        },
                        "tie_break": "Exact score ties select the first remaining candidate in original zero-based catalog order",
                        "conversion": {
                            "sRGB_transfer": "c / 12.92 for c <= 0.04045; ((c + 0.055) / 1.055) ** 2.4 otherwise",
                            "xyz_white_point": "D65, 2-degree reference white (0.95047, 1.0, 1.08883)",
                            "lab_piecewise_constants": {
                                "epsilon": LAB_EPSILON,
                                "kappa": LAB_KAPPA,
                            },
                            "implementation": "NumPy float64; standard sRGB-to-XYZ and CIELAB equations",
                        },
                    },
                    "limitations": [
                        "This palette has no color-vision-deficiency safety guarantee; the fixed anchors include red and green.",
                        "A contrast threshold against white does not guarantee legibility for every line width, background, display, or print process.",
                    ],
                },
            }
        ],
        "aliases": [{"alias": ALIAS, "name": CUSTOM_NAME}],
    }


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=root / "assets" / "palette-catalog.json")
    parser.add_argument("--output", type=Path, default=root / "assets" / "custom-palettes.json")
    args = parser.parse_args()

    manifest = build_manifest(args.catalog)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    args.output.write_text(serialized, encoding="utf-8")
    palette = manifest["categorical"][0]
    steps = palette["metadata"]["selection"]["added_candidate_steps"]
    print(f"Wrote {args.output}: {', '.join(palette['colors'])}")
    print(
        "Added Glasbey indices (zero-based): "
        + ", ".join(str(step["catalog_index_zero_based"]) for step in steps)
    )


if __name__ == "__main__":
    main()

