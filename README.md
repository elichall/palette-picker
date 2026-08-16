# Palette Picker

Vibe coded small script for use in my ricing endeavors. I wanted a way to take palettes from art, images, and themes and find my terminal emulator's (ghostty) closest existing palette for use in system theming. The intention for it is to be imported into my broader nix ecosystem.

## Purpose

Match a target list of colors to the closest palette in a repository — built for
picking Ghostty terminal themes that fit an arbitrary color assortment.

Palettes are treated as discrete point clouds in the CIELAB (L\*a\*b\*) color
space. RGB is device-dependent and non-linear; in CIELAB, Euclidean distances
correlate with human perceptual differences, so each color's identity is
preserved instead of averaging palettes down to a centroid.

## Features

- RGB → CIELAB conversion via scikit-image (`rgb2lab`).
- Three set-to-set distance metrics:
  - **Hungarian** — optimal 1:1 pairing via linear assignment (equal-size palettes).
  - **Hausdorff** — max distance from any target point to its nearest candidate (variable sizes).
  - **EMD** — earth mover's distance over uniform color distributions (`pot`).
- Auto-fallback: `hungarian` falls back to `hausdorff` when palette sizes differ.
- Vectorized repository search via NumPy broadcasting when memory allows.
- Ghostty theme import: pull the full upstream theme catalog into a cache as
  per-theme JSON repo files (via the `--ghostty-import` toggle).

## Environment

The environment is nix-managed via flakes.

```bash
nix develop
# or, with direnv:
direnv exec . <command>
```

The dev shell provides `python3` with `numpy`, `scipy`, `scikit-image`, `pot`,
`pytest`, and `ruff`.

## Nix

The flake exposes a `default` package that puts the `palette-picker` console
script on PATH (the Ghostty importer is a built-in toggle, not a separate
binary). It supports `x86_64-linux`, `aarch64-linux`, `x86_64-darwin`, and
`aarch64-darwin`.

```bash
nix build .#default
nix run .# -- --help
nix profile install .#default
```

To use it in a broader nix ecosystem, add it as a flake input:

```nix
{
  inputs.palette-picker.url = "path:/home/you/palette-picker"; # or github:<owner>/palette-picker
  outputs = { self, nixpkgs, palette-picker, ... }: {
    nixosConfigurations.my = nixpkgs.lib.nixosSystem {
      modules = [
        { environment.systemPackages = [ palette-picker.packages.${pkgs.system}.default ]; }
      ];
    };
  };
}
```

or add it to `home.packages` on nix-darwin / home-manager.

## Usage

### CLI

```bash
# Match a target against the cached upstream Ghostty catalog
python -m palette_picker.cli --target target.json --metric hungarian --top-k 5

# Match against any directory of palette JSON files
palette-picker --target target.json --repo themes/ --metric emd
```

| Flag | Default | Description |
| --- | --- | --- |
| `--ghostty-import` | off | import Ghostty themes instead of matching |
| `--target` | required (matching) | JSON file with the target colors |
| `--repo` | cached catalog | directory of JSON palette files |
| `--metric` | `hungarian` | `hungarian`, `hausdorff`, or `emd` |
| `--top-k` | `1` | number of best matches to print |

Without `--repo`, the CLI matches against the cached catalog. The cache lives
in `dev/catalogs/` (gitignored) in the source tree, or under
`$XDG_CACHE_HOME/palette-picker/` (`~/.cache/palette-picker/`) when installed
(e.g. from the read-only nix store). If it hasn't been fetched yet, the CLI
prints a hint to run `palette-picker --ghostty-import --catalog --update`.

### Library

```python
from palette_picker import colors_to_lab, load_repository, load_target, rank_repository

target_lab = colors_to_lab(load_target("target.json")["colors"])
repo = load_repository("themes/")
ranked = rank_repository(target_lab, [colors_to_lab(p["colors"]) for p in repo], metric="emd")
print(repo[ranked[0][0]]["name"])
```

### Importing Ghostty themes

```bash
# Clone (or pull) the upstream Ghostty theme catalog into the cache
palette-picker --ghostty-import --catalog --update
# Reuse an already-cached catalog without touching the network
palette-picker --ghostty-import --catalog

# Convert the locally bundled Ghostty themes into a JSON repo instead
palette-picker --ghostty-import --out themes/
# optional: append background/foreground/cursor/selection colors to each palette
palette-picker --ghostty-import --out themes/ --with-ui

# The module entrypoint is equivalent
python -m palette_picker.ghostty --catalog --update
```

| Flag | Description |
| --- | --- |
| `--catalog` | operate on the cached upstream catalog |
| `--update` | with `--catalog`: clone or pull the upstream repo, then reconvert |
| `--cache` | catalog cache directory (default: `dev/catalogs` in-tree, or `$XDG_CACHE_HOME/palette-picker` when installed; override via `PALETTE_PICKER_CACHE`) |
| `--out` | output directory (optional with `--catalog`) |
| `--source` | directory of local Ghostty theme files (default: auto-detect bundled themes) |
| `--with-ui` | append the 6 UI colors (background/foreground/cursor/selection) |

The catalog is a shallow clone of the upstream iTerm2 color-schemes repo
(`mbadolato/iTerm2-Color-Schemes`), the canonical source Ghostty syncs from
weekly; its `ghostty/` folder is converted to one JSON file per theme. The
source theme directory for `--out` is auto-detected via `--source`,
`GHOSTTY_RESOURCES_DIR`, `ghostty +list-themes --plain --path`, common install
paths, or a `nix build nixpkgs#ghostty` lookup.

Any directory of palette JSON files works as a repo — the cache is just the
default — so users can add their own palette repositories and matching behaves
identically.

## JSON schema

Targets and palettes share a schema — a bare list of hex strings, an object
with a `colors` key (list or a named-colors mapping), or a bare named-colors
mapping:

```json
{ "name": "Catppuccin Mocha", "colors": ["#45475A", "#F38BA8", "..."] }
```

```json
{
  "champions_tunic_blue": "#00A3E0",
  "silent_princess_petal": "#88C7DC",
  "korok_forest_gold": "#E5B83B"
}
```

The repository loader picks up every `*.json` file in a directory (sorted by
filename). Ghostty theme files (INI-style `key = value`) are supported by the
`--ghostty-import` converter, which normalizes hex and named X11 colors to
`#RRGGBB`.

## Development

```bash
direnv exec . pytest        # run the test suite
direnv exec . ruff check src tests
```

## Project layout

```
src/palette_picker/
  color.py     # hex parsing, RGB -> CIELAB
  metrics.py   # cost matrix, hungarian, hausdorff, emd
  search.py    # repository ranking with vectorized cost matrices
  io.py        # JSON target/repo loading (list, colors, or named-color maps)
  ghostty.py   # Ghostty theme parser + importer
  catalog.py   # upstream catalog cache (clone/pull/ensure)
  cli.py       # palette-picker CLI
tests/         # pytest suite
```
