"""Freeze sourced numeric palettes; build-only dependencies, no plotting changes.

python build_palette_catalog.py --deps PATH_TO_BUILD_ONLY_PACKAGES
Needs requests, numpy, matplotlib, SciencePlots==2.2.2, cmcrameri==1.10,
colorcet==3.2.1. Runtime helpers only need the resulting JSON and matplotlib.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
import re
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--deps", type=Path)
    args = parser.parse_args()
    if args.deps:
        sys.path.insert(0, str(args.deps))
    import requests
    import numpy as np
    import matplotlib as mpl
    import matplotlib.colors as mcolors
    import scienceplots
    import cmcrameri.cm as cmc
    import colorcet as cc

    root = Path(__file__).resolve().parents[1]
    assets = root / "assets"
    licenses = assets / "palette-licenses"
    licenses.mkdir(exist_ok=True)
    cache = assets / "palette-source-snapshots"
    cache.mkdir(exist_ok=True)
    provenance = []

    def fetch(url, filename):
        # Reuse exact downloaded inputs on subsequent builds; delete only the
        # desired cached source explicitly when intentionally refreshing it.
        path = cache / filename
        if not path.exists():
            response = requests.get(url, timeout=45)
            response.raise_for_status()
            path.write_bytes(response.content)
        data = path.read_bytes()
        provenance.append({"url": url, "snapshot": str(path.relative_to(assets)).replace("\\", "/"),
                           "sha256": hashlib.sha256(data).hexdigest()})
        return data.decode("utf-8-sig")

    categorical = []
    continuous = []

    def cat(name, colors, family, source):
        categorical.append(dict(name=name, colors=[mcolors.to_hex(color).upper() for color in colors], family=family, source=source))

    legacy = {
        "colorblind": ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#000000", "#F0E442"],
        "vivid": ["#0072BD", "#D95319", "#EDB120", "#7E2F8E", "#77AC30", "#4DBEEE", "#A2142F"],
        "muted": ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3", "#937860", "#DA8BC3", "#8C8C8C"],
        "monochrome": ["#000000", "#383838", "#686868", "#989898"],
    }
    for name, colors in legacy.items():
        cat(name, colors, "legacy", "Existing publication-plot palette; unchanged")

    for name in ("bright", "vibrant", "muted", "high-contrast", "light"):
        path = Path(scienceplots.__file__).parent / "styles/color" / f"{name}.mplstyle"
        colors = re.findall(r"'([0-9a-fA-F]{6})'", path.read_text())
        cat("tol-"+name, ["#"+c for c in colors], "Paul Tol / SciencePlots 2.2.2",
            "https://github.com/garrettj403/SciencePlots/blob/v2.2.2/src/scienceplots/styles/color/"+path.name)

    ggsci_url = "https://raw.githubusercontent.com/nanxstats/ggsci/master/R/palettes.R"
    ggsci = fetch(ggsci_url, "ggsci-palettes.R")
    ggsci_description = fetch("https://raw.githubusercontent.com/nanxstats/ggsci/master/DESCRIPTION", "ggsci-DESCRIPTION")
    for name in ("npg", "aaas", "nejm", "lancet", "jama"):
        match = re.search(r'ggsci_db\$"'+name+r'"\$"[^"]+"\s*<-\s*c\((.*?)\n\)', ggsci, re.S)
        if not match:
            raise ValueError(f"No source palette found: {name}")
        cat("ggsci-"+name, re.findall(r'#[0-9A-Fa-f]{6}', match[1]), "ggsci journal-inspired", ggsci_url)

    brewer_url = "https://raw.githubusercontent.com/axismaps/colorbrewer/master/export/colorbrewer.json"
    brewer = json.loads(fetch(brewer_url, "colorbrewer.json"))

    def brewer_colors(name, n):
        return [mcolors.to_hex(np.array([int(v) for v in re.findall(r'\d+', rgb)])/255).upper()
                for rgb in brewer[name][str(n)]]

    for name, n in (("Dark2", 8), ("Set1", 9), ("Set2", 8), ("Paired", 12), ("Accent", 8)):
        cat("brewer-"+name.lower(), brewer_colors(name, n), "ColorBrewer", brewer_url)
    cat("colorcet-glasbey", cc.glasbey_bw_minc_20_maxl_70, "Colorcet 3.2.1 / Glasbey",
        "https://colorcet.holoviz.org/user_guide/Categorical.html")

    def cmap(name, colors, kind, family, source):
        table = np.asarray(colors, dtype=float)
        if table.shape[1] == 4:
            table = table[:, :3]
        if table.shape != (256, 3) or not np.isfinite(table).all() or table.min() < 0 or table.max() > 1:
            raise ValueError(f"Invalid colormap table: {name}")
        continuous.append(dict(name=name, kind=kind, rgb=np.round(table, 9).tolist(), family=family, source=source))

    sample = np.linspace(0, 1, 256)
    for name, kind in (("batlow", "sequential"), ("vik", "diverging"), ("romaO", "cyclic")):
        cmap("crameri-"+name.lower(), getattr(cmc, name)(sample), kind, "Scientific colour maps / cmcrameri 1.10",
             "https://github.com/callumrollo/cmcrameri")
    for name, kind in (("fire", "sequential"), ("coolwarm", "diverging"), ("colorwheel", "cyclic")):
        cmap("colorcet-"+name, cc.cm[name](sample), kind, "Colorcet 3.2.1",
             "https://github.com/holoviz/colorcet")
    for name, n, kind in (("Blues", 9, "sequential"), ("RdBu", 11, "diverging")):
        source_colors = brewer_colors(name, n)
        table = mcolors.LinearSegmentedColormap.from_list(name, source_colors)(sample)
        cmap("brewer-"+name.lower(), table, kind, "ColorBrewer / 256-sample linear RGB interpolation", brewer_url)

    aliases = {"color-blind": "colorblind", "okabe-ito": "colorblind", "bright": "vivid",
               "journal": "muted", "mono": "monochrome", "grayscale": "monochrome", "greyscale": "monochrome"}
    aliases.update({name: "ggsci-"+name for name in ("npg", "aaas", "nejm", "lancet", "jama")})
    aliases.update({"batlow": "crameri-batlow", "vik": "crameri-vik", "romao": "crameri-romao",
                    "glasbey": "colorcet-glasbey"})
    # User-defined palettes are a maintained source input, not an ephemeral
    # edit to the generated catalog. Keep them across catalog rebuilds.
    custom_path = assets / "custom-palettes.json"
    if custom_path.exists():
        custom = json.loads(custom_path.read_text(encoding="utf-8"))
        if custom.get("schema_version") != 1:
            raise ValueError("Unsupported custom palette manifest schema")
        for entry in custom["categorical"]:
            if entry["name"] in {item["name"] for item in categorical}:
                raise ValueError(f"Duplicate palette name: {entry['name']}")
            cat(entry["name"], entry["colors"], entry["family"], entry["source"])
        for entry in custom.get("aliases", []):
            if entry["alias"] in aliases:
                raise ValueError(f"Duplicate palette alias: {entry['alias']}")
            aliases[entry["alias"]] = entry["name"]
        provenance.append({"url": "user-maintained custom palette manifest",
                           "snapshot": "custom-palettes.json",
                           "sha256": hashlib.sha256(custom_path.read_bytes()).hexdigest()})
    catalog = {"schema_version": 1, "categorical": categorical, "continuous": continuous,
               "aliases": [{"alias": k, "name": v} for k, v in aliases.items()],
               "source_inputs": provenance,
               "build_versions": {n: importlib.metadata.version(n) for n in ("SciencePlots", "cmcrameri", "colorcet")}}
    (assets / "palette-catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, separators=(",", ":"))+"\n", encoding="utf-8")

    for repo, filename, url in (
        ("SciencePlots", "SciencePlots-LICENSE.txt", "https://raw.githubusercontent.com/garrettj403/SciencePlots/master/LICENSE"),
        ("ggsci", "ggsci-LICENSE.txt", "https://raw.githubusercontent.com/gcc-mirror/gcc/master/COPYING3"),
        ("ColorBrewer", "ColorBrewer-LICENSE.txt", "https://raw.githubusercontent.com/axismaps/colorbrewer/master/LICENCE.txt"),
        ("cmcrameri", "cmcrameri-LICENSE.txt", "https://raw.githubusercontent.com/callumrollo/cmcrameri/main/LICENSE.txt"),
        ("Colorcet", "Colorcet-LICENSE.txt", "https://raw.githubusercontent.com/holoviz/colorcet/main/LICENSE.txt"),
    ):
        try:
            text = fetch(url, filename)
            (licenses / filename).write_text(text, encoding="utf-8")
        except requests.HTTPError:
            # The package metadata for ggsci specifies GPL-3; retain a source
            # pointer rather than guessing if a repository changes its path.
            (licenses / filename).write_text(f"Upstream: {url}\nSee repository license and package metadata.\n", encoding="utf-8")
    (licenses / "ATTRIBUTION.md").write_text(
        "# Palette data attribution\n\n"
        "Frozen numeric palette data are sourced from Paul Tol via SciencePlots, Nan Xiao's ggsci, "
        "ColorBrewer (Cynthia Brewer, Mark Harrower and Pennsylvania State University), "
        "Fabio Crameri's Scientific colour maps via Callum Rollo's cmcrameri, and HoloViz Colorcet "
        "(Peter Kovesi continuous maps and Glasbey categorical maps).\n\n"
        "See each JSON entry's source URL and the accompanying upstream notices. "
        "ggsci DESCRIPTION declares GPL (>= 3); GPLv3 text is retained from GNU GCC's mirror. "
        "ggsci palettes are journal-inspired, not official journal requirements. "
        "Colorcet Glasbey uses the white-background variant glasbey_bw_minc_20_maxl_70. "
        "ColorBrewer continuous maps are interpolated to 256 RGB samples; Crameri/Colorcet tables "
        "are sampled at 256 positions and rounded to nine decimal places. Original four palettes are unchanged. "
        "Custom palettes retain user-provided anchors and select extensions from the frozen Colorcet pool; "
        "see custom-palettes.json for exact selection provenance.\n",
        encoding="utf-8")
    print(f"Catalog written: {len(categorical)} categorical, {len(continuous)} continuous")


if __name__ == "__main__":
    main()
