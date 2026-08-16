from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

_HEX_RE = re.compile(r"^(?:#)?([0-9a-fA-F]{6})$")

_UI_KEYS = (
    "background",
    "foreground",
    "cursor-color",
    "cursor-text",
    "selection-background",
    "selection-foreground",
)

# Standard X11 / CSS color names (Ghostty accepts named X11 colors).
X11_COLORS: dict[str, str] = {
    "aliceblue": "#F0F8FF",
    "antiquewhite": "#FAEBD7",
    "aqua": "#00FFFF",
    "aquamarine": "#7FFFD4",
    "azure": "#F0FFFF",
    "beige": "#F5F5DC",
    "bisque": "#FFE4C4",
    "black": "#000000",
    "blanchedalmond": "#FFEBCD",
    "blue": "#0000FF",
    "blueviolet": "#8A2BE2",
    "brown": "#A52A2A",
    "burlywood": "#DEB887",
    "cadetblue": "#5F9EA0",
    "chartreuse": "#7FFF00",
    "chocolate": "#D2691E",
    "coral": "#FF7F50",
    "cornflowerblue": "#6495ED",
    "cornsilk": "#FFF8DC",
    "crimson": "#DC143C",
    "cyan": "#00FFFF",
    "darkblue": "#00008B",
    "darkcyan": "#008B8B",
    "darkgoldenrod": "#B8860B",
    "darkgray": "#A9A9A9",
    "darkgreen": "#006400",
    "darkgrey": "#A9A9A9",
    "darkkhaki": "#BDB76B",
    "darkmagenta": "#8B008B",
    "darkolivegreen": "#556B2F",
    "darkorange": "#FF8C00",
    "darkorchid": "#9932CC",
    "darkred": "#8B0000",
    "darksalmon": "#E9967A",
    "darkseagreen": "#8FBC8F",
    "darkslateblue": "#483D8B",
    "darkslategray": "#2F4F4F",
    "darkslategrey": "#2F4F4F",
    "darkturquoise": "#00CED1",
    "darkviolet": "#9400D3",
    "deeppink": "#FF1493",
    "deepskyblue": "#00BFFF",
    "dimgray": "#696969",
    "dimgrey": "#696969",
    "dodgerblue": "#1E90FF",
    "firebrick": "#B22222",
    "floralwhite": "#FFFAF0",
    "forestgreen": "#228B22",
    "fuchsia": "#FF00FF",
    "gainsboro": "#DCDCDC",
    "ghostwhite": "#F8F8FF",
    "gold": "#FFD700",
    "goldenrod": "#DAA520",
    "gray": "#808080",
    "green": "#008000",
    "greenyellow": "#ADFF2F",
    "grey": "#808080",
    "honeydew": "#F0FFF0",
    "hotpink": "#FF69B4",
    "indianred": "#CD5C5C",
    "indigo": "#4B0082",
    "ivory": "#FFFFF0",
    "khaki": "#F0E68C",
    "lavender": "#E6E6FA",
    "lavenderblush": "#FFF0F5",
    "lawngreen": "#7CFC00",
    "lemonchiffon": "#FFFACD",
    "lightblue": "#ADD8E6",
    "lightcoral": "#F08080",
    "lightcyan": "#E0FFFF",
    "lightgoldenrodyellow": "#FAFAD2",
    "lightgray": "#D3D3D3",
    "lightgreen": "#90EE90",
    "lightgrey": "#D3D3D3",
    "lightpink": "#FFB6C1",
    "lightsalmon": "#FFA07A",
    "lightseagreen": "#20B2AA",
    "lightskyblue": "#87CEFA",
    "lightslategray": "#778899",
    "lightslategrey": "#778899",
    "lightsteelblue": "#B0C4DE",
    "lightyellow": "#FFFFE0",
    "lime": "#00FF00",
    "limegreen": "#32CD32",
    "linen": "#FAF0E6",
    "magenta": "#FF00FF",
    "maroon": "#800000",
    "mediumaquamarine": "#66CDAA",
    "mediumblue": "#0000CD",
    "mediumorchid": "#BA55D3",
    "mediumpurple": "#9370DB",
    "mediumseagreen": "#3CB371",
    "mediumslateblue": "#7B68EE",
    "mediumspringgreen": "#00FA9A",
    "mediumturquoise": "#48D1CC",
    "mediumvioletred": "#C71585",
    "midnightblue": "#191970",
    "mintcream": "#F5FFFA",
    "mistyrose": "#FFE4E1",
    "moccasin": "#FFE4B5",
    "navajowhite": "#FFDEAD",
    "navy": "#000080",
    "oldlace": "#FDF5E6",
    "olive": "#808000",
    "olivedrab": "#6B8E23",
    "orange": "#FFA500",
    "orangered": "#FF4500",
    "orchid": "#DA70D6",
    "palegoldenrod": "#EEE8AA",
    "palegreen": "#98FB98",
    "paleturquoise": "#AFEEEE",
    "palevioletred": "#DB7093",
    "papayawhip": "#FFEFD5",
    "peachpuff": "#FFDAB9",
    "peru": "#CD853F",
    "pink": "#FFC0CB",
    "plum": "#DDA0DD",
    "powderblue": "#B0E0E6",
    "purple": "#800080",
    "rebeccapurple": "#663399",
    "red": "#FF0000",
    "rosybrown": "#BC8F8F",
    "royalblue": "#4169E1",
    "saddlebrown": "#8B4513",
    "salmon": "#FA8072",
    "sandybrown": "#F4A460",
    "seagreen": "#2E8B57",
    "seashell": "#FFF5EE",
    "sienna": "#A0522D",
    "silver": "#C0C0C0",
    "skyblue": "#87CEEB",
    "slateblue": "#6A5ACD",
    "slategray": "#708090",
    "slategrey": "#708090",
    "snow": "#FFFAFA",
    "springgreen": "#00FF7F",
    "steelblue": "#4682B4",
    "tan": "#D2B48C",
    "teal": "#008080",
    "thistle": "#D8BFD8",
    "tomato": "#FF6347",
    "turquoise": "#40E0D0",
    "violet": "#EE82EE",
    "wheat": "#F5DEB3",
    "white": "#FFFFFF",
    "whitesmoke": "#F5F5F5",
    "yellow": "#FFFF00",
    "yellowgreen": "#9ACD32",
}


def _strip_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    return value


def normalize_color(value: str) -> str:
    """Return a canonical ``#RRGGBB`` (uppercase) for a hex or named X11 color."""
    value = _strip_quotes(value)
    match = _HEX_RE.match(value)
    if match:
        return "#" + match.group(1).upper()
    named = X11_COLORS.get(value.lower())
    if named is not None:
        return named
    raise ValueError(f"invalid color: {value!r}")


def parse_theme_file(path: str | Path) -> dict[str, list[str]]:
    """Parse a Ghostty theme file into ``{key: [value, ...]}`` (palette repeats)."""
    entries: dict[str, list[str]] = {}
    for raw in Path(path).read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        entries.setdefault(key.strip(), []).append(_strip_quotes(value))
    return entries


def theme_colors(
    parsed: dict[str, list[str]],
    *,
    include_ui: bool = False,
    source: str = "<theme>",
) -> list[str]:
    """Extract the 16 ANSI colors (indices 0-15) and optionally the UI colors."""
    ansi: dict[int, str] = {}
    for entry in parsed.get("palette", []):
        idx, _, color = entry.partition("=")
        try:
            n = int(idx.strip(), 0)
        except ValueError:
            continue
        if 0 <= n <= 15:
            ansi[n] = normalize_color(color)

    colors = [ansi[i] for i in range(16) if i in ansi]
    if len(colors) != 16:
        warnings.warn(
            f"{source}: expected ANSI palette indices 0-15, got {len(colors)}; "
            "missing indices will be skipped",
            stacklevel=2,
        )

    if include_ui:
        for key in _UI_KEYS:
            for entry in parsed.get(key, []):
                colors.append(normalize_color(entry))
    return colors


def theme_to_json(path: str | Path, *, include_ui: bool = False) -> dict[str, object]:
    """Convert a single Ghostty theme file to this project's palette JSON schema."""
    path = Path(path)
    parsed = parse_theme_file(path)
    colors = theme_colors(parsed, include_ui=include_ui, source=str(path))
    if not colors:
        raise ValueError(f"no colors found in {path}")
    return {"name": path.name, "colors": colors}


def convert_all(
    source_dir: str | Path,
    out_dir: str | Path,
    *,
    include_ui: bool = False,
    skip_invalid: bool = False,
) -> int:
    """Convert every file in ``source_dir`` to one JSON palette in ``out_dir``."""
    source_dir = Path(source_dir)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for path in sorted(source_dir.iterdir()):
        if not path.is_file():
            continue
        try:
            if skip_invalid:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    theme = theme_to_json(path, include_ui=include_ui)
            else:
                theme = theme_to_json(path, include_ui=include_ui)
        except ValueError:
            if not skip_invalid:
                raise
            continue
        (out_dir / f"{path.name}.json").write_text(json.dumps(theme, indent=2) + "\n")
        count += 1
    return count


def _via_ghostty_cli() -> Path | None:
    binary = shutil.which("ghostty")
    if binary is None:
        return None
    try:
        result = subprocess.run(
            [binary, "+list-themes", "--plain", "--path"],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    for line in result.stdout.splitlines():
        name_path = line.rsplit(" ", 1)
        if len(name_path) == 2 and name_path[0].endswith("(resources)"):
            candidate = Path(name_path[1])
            if candidate.is_file():
                return candidate.parent
    return None


def _via_common_paths() -> Path | None:
    candidates: list[Path] = [
        Path("/usr/share/ghostty/themes"),
        Path("/usr/local/share/ghostty/themes"),
        Path("/opt/homebrew/share/ghostty/themes"),
    ]
    candidates.extend(Path("/nix/store").glob("*ghostty*/share/ghostty/themes"))
    for candidate in candidates:
        if candidate.is_dir() and any(candidate.iterdir()):
            return candidate
    return None


def _via_nix_build() -> Path | None:
    if shutil.which("nix") is None:
        return None
    try:
        result = subprocess.run(
            ["nix", "build", "nixpkgs#ghostty", "--no-link", "--print-out-paths"],
            capture_output=True,
            text=True,
            timeout=600,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    store_path = result.stdout.strip()
    if not store_path:
        return None
    candidate = Path(store_path) / "share/ghostty/themes"
    return candidate if candidate.is_dir() else None


def locate_theme_dir(explicit: str | Path | None = None) -> Path | None:
    """Locate the bundled Ghostty themes directory."""
    if explicit is not None:
        candidate = Path(explicit)
        return candidate if candidate.is_dir() else None

    env_dir = os.environ.get("GHOSTTY_RESOURCES_DIR")
    if env_dir:
        candidate = Path(env_dir) / "themes"
        if candidate.is_dir():
            return candidate

    for probe in (_via_ghostty_cli, _via_common_paths, _via_nix_build):
        candidate = probe()
        if candidate is not None:
            return candidate
    return None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ghostty-import",
        description=(
            "Convert Ghostty themes into one JSON file per theme, using the "
            "palette-picker repo schema, from bundled themes or a cached "
            "upstream catalog."
        ),
    )
    parser.add_argument(
        "--catalog",
        action="store_true",
        help="use the cached upstream Ghostty catalog instead of local themes",
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="with --catalog: clone or pull the upstream repo into the cache",
    )
    parser.add_argument(
        "--cache",
        help="catalog cache directory (default: dev/catalogs, gitignored)",
    )
    parser.add_argument("--out", help="output directory for per-theme JSON files")
    parser.add_argument(
        "--source",
        help="directory of Ghostty theme files (default: auto-detect bundled themes)",
    )
    parser.add_argument(
        "--with-ui",
        action="store_true",
        help="append background/foreground/cursor/selection colors to each palette",
    )
    parser.add_argument("--quiet", action="store_true", help="suppress summary output")
    return parser


def _copy_json_repo(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for path in src.glob("*.json"):
        shutil.copy2(path, dst / path.name)


def _catalog_mode(args: argparse.Namespace) -> int:
    from palette_picker.catalog import CatalogMissingError, ensure_catalog

    try:
        themes = ensure_catalog(args.cache, update=args.update, include_ui=args.with_ui)
    except CatalogMissingError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    out: Path | str = themes
    if args.out:
        out = Path(args.out)
        _copy_json_repo(themes, out)
    if not args.quiet:
        count = len(list(themes.glob("*.json")))
        print(f"catalog ready at {out} ({count} themes)")
    return 0


def _local_mode(args: argparse.Namespace) -> int:
    if not args.out:
        print("--out is required without --catalog", file=sys.stderr)
        return 1
    source_dir = locate_theme_dir(args.source)
    if source_dir is None:
        print(
            "could not locate Ghostty themes; install ghostty or pass --source <theme_dir>",
            file=sys.stderr,
        )
        return 1
    count = convert_all(source_dir, args.out, include_ui=args.with_ui)
    if not args.quiet:
        print(f"wrote {count} themes from {source_dir} to {args.out}")
    return 0


def run_import(args: argparse.Namespace) -> int:
    """Run the ghostty theme import from already-parsed arguments."""
    if args.catalog:
        return _catalog_mode(args)
    return _local_mode(args)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.update and not args.catalog:
        parser.error("--update requires --catalog")
    return run_import(args)


if __name__ == "__main__":
    sys.exit(main())
