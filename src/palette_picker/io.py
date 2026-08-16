from __future__ import annotations

import json
from pathlib import Path

from palette_picker.color import parse_hex


def _palette_colors(obj: object) -> list[object]:
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        colors = obj.get("colors")
        if colors is not None:
            return list(colors.values()) if isinstance(colors, dict) else colors
        return list(obj.values())
    raise ValueError(f"expected a JSON list or object, got {type(obj).__name__}")


def _parse_palette_object(obj: object, name: str) -> dict[str, object]:
    """Normalize a JSON palette into {\"name\": str, \"colors\": [hex, ...]}.

    Accepted input shapes:
    - a bare list of hex strings
    - {\"colors\": [hex, ...]}
    - {\"colors\": {\"label\": hex, ...}}  (named-colors mapping)
    - {\"label\": hex, ...}               (bare named-colors mapping)
    """
    colors = _palette_colors(obj)
    if not isinstance(colors, list):
        raise ValueError(f"{name}: 'colors' must be a list of hex strings")
    if not colors:
        raise ValueError(f"{name}: 'colors' is empty")
    for c in colors:
        parse_hex(str(c))
    palette_name = obj.get("name") if isinstance(obj, dict) else None
    return {"name": palette_name if isinstance(palette_name, str) else name, "colors": colors}


def load_palette(path: str | Path) -> dict[str, object]:
    """Load a single palette file (list, {\"colors\": [...]}, or a {\"name\": hex} map)."""
    path = Path(path)
    with path.open() as f:
        obj = json.load(f)
    return _parse_palette_object(obj, path.stem)


def load_target(path: str | Path) -> dict[str, object]:
    """Load the target color list; same schema as a palette."""
    return load_palette(path)


def load_repository(directory: str | Path) -> list[dict[str, object]]:
    """Load every *.json file in a directory as a palette, sorted by name."""
    directory = Path(directory)
    if not directory.is_dir():
        raise ValueError(f"repository path is not a directory: {directory}")
    paths = sorted(directory.glob("*.json"))
    if not paths:
        raise ValueError(f"no *.json palette files found in {directory}")
    return [load_palette(p) for p in paths]
