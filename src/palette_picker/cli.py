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
        description="Match a target list of colors to the closest palette in a repository.",
    )
    parser.add_argument("--target", required=True, help="JSON file with the target colors")
    parser.add_argument("--repo", required=True, help="directory of JSON palette files")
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
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    target = load_target(args.target)
    target_lab = colors_to_lab(target["colors"])

    palettes = load_repository(args.repo)
    repository = [colors_to_lab(p["colors"]) for p in palettes]

    results = rank_repository(target_lab, repository, metric=args.metric)
    for rank, (index, score) in enumerate(results[: args.top_k], start=1):
        name = palettes[index]["name"]
        print(f"{rank}. {name} (index {index}): {score:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
