from __future__ import annotations

import re

import numpy as np
from skimage.color import rgb2lab

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")


def parse_hex(hex_string: str) -> np.ndarray:
    """Parse ``#RRGGBB`` or ``RRGGBB`` into a uint8 RGB array."""
    match = _HEX_RE.match(hex_string.strip())
    if match is None:
        raise ValueError(f"invalid hex color: {hex_string!r}")
    value = match.group(1)
    return np.array(
        [int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)],
        dtype=np.uint8,
    )


def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """Convert an (N, 3) or (3,) RGB array (uint8/int/float in [0, 255]) to L*a*b*."""
    arr = np.asarray(rgb, dtype=np.float64)
    if arr.shape[-1] != 3:
        raise ValueError(f"expected last dimension of size 3, got {arr.shape}")
    arr = arr / 255.0
    return rgb2lab(arr)


def hex_to_lab(hex_string: str) -> np.ndarray:
    """Convert a single hex color to its L*a*b* triplet."""
    return rgb_to_lab(parse_hex(hex_string))


def colors_to_lab(colors: list[str]) -> np.ndarray:
    """Convert a list of hex color strings into an (N, 3) L*a*b* array."""
    if not colors:
        raise ValueError("color list is empty")
    rgb = np.stack([parse_hex(c) for c in colors])
    return rgb_to_lab(rgb)
