from __future__ import annotations

import argparse
import sys

from palette_picker.color import colors_to_lab
from palette_picker.io import load_repository, load_target
from palette_picker.metrics import SUPPORTED_METRICS
from palette_picker.search import rank_repository


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="palette-picker",
        description=(
            "Match a target list of colors to the closest palette in a "
            "repository, or import the Ghostty theme catalog with --ghostty-import."
        ),
    )
    parser.add_argument(
        "--ghostty-import",
        action="store_true",
        help="import Ghostty themes instead of matching (see flags below)",
    )
    parser.add_argument("--target", help="JSON file with the target colors")
    parser.add_argument(
        "--repo",
        help="directory of JSON palette files (default: cached ghostty catalog)",
    )
    parser.add_argument(
        "--metric",
        choices=SUPPORTED_METRICS,
        default="hungarian",
        help="set-to-set distance metric (default: hungarian)",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=1,
        help="number of best matches to print (default: 1)",
    )
    parser.add_argument(
        "--catalog",
        action="store_true",
        help="with --ghostty-import: use the cached upstream Ghostty catalog",
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="with --ghostty-import --catalog: clone or pull the upstream repo",
    )
    parser.add_argument(
        "--cache",
        help="catalog cache directory (default: dev/catalogs, or $XDG_CACHE_HOME/palette-picker)",
    )
    parser.add_argument(
        "--out",
        help="with --ghostty-import: output directory for per-theme JSON files",
    )
    parser.add_argument(
        "--source",
        help="with --ghostty-import: directory of local Ghostty theme files",
    )
    parser.add_argument(
        "--with-ui",
        action="store_true",
        help="with --ghostty-import: append UI colors to each palette",
    )
    parser.add_argument("--quiet", action="store_true", help="suppress summary output")
    return parser


def _run_match(args: argparse.Namespace) -> int:
    if not args.target:
        print("--target is required for matching (or use --ghostty-import)", file=sys.stderr)
        return 1

    target = load_target(args.target)
    target_lab = colors_to_lab(target["colors"])

    if args.repo:
        repo_dir = args.repo
    else:
        from palette_picker.catalog import CatalogMissingError, ensure_catalog

        try:
            repo_dir = ensure_catalog()
        except CatalogMissingError as exc:
            print(str(exc), file=sys.stderr)
            print(
                "hint: run 'palette-picker --ghostty-import --catalog --update' to fetch it",
                file=sys.stderr,
            )
            return 1

    palettes = load_repository(repo_dir)
    repository = [colors_to_lab(p["colors"]) for p in palettes]

    results = rank_repository(target_lab, repository, metric=args.metric)
    for rank, (index, score) in enumerate(results[: args.top_k], start=1):
        name = palettes[index]["name"]
        print(f"{rank}. {name} (index {index}): {score:.4f}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.update and not args.catalog:
        parser.error("--update requires --catalog")

    if args.ghostty_import:
        from palette_picker.ghostty import run_import

        return run_import(args)
    return _run_match(args)


if __name__ == "__main__":
    sys.exit(main())
