import numpy as np
import pytest

from palette_picker.color import colors_to_lab, hex_to_lab, parse_hex, rgb_to_lab


@pytest.mark.parametrize(
    ("hex_string", "expected"),
    [
        ("#000000", [0, 0, 0]),
        ("FFFFFF", [255, 255, 255]),
        ("#1a1b26", [26, 27, 38]),
        ("#f7768e", [247, 118, 142]),
    ],
)
def test_parse_hex_valid(hex_string, expected):
    np.testing.assert_array_equal(parse_hex(hex_string), np.array(expected, dtype=np.uint8))


@pytest.mark.parametrize("bad", ["", "#12345", "#1234567", "12345", "gggggg", "not a color"])
def test_parse_hex_invalid(bad):
    with pytest.raises(ValueError):
        parse_hex(bad)


def test_rgb_to_lab_black_white():
    lab = rgb_to_lab(np.array([[0, 0, 0], [255, 255, 255]], dtype=np.uint8))
    assert lab.shape == (2, 3)
    np.testing.assert_allclose(lab[0], [0, 0, 0], atol=1e-8)
    np.testing.assert_allclose(lab[1], [100, 0, 0], atol=1e-2)


def test_hex_to_lab_single():
    lab = hex_to_lab("#808080")
    assert lab.shape == (3,)
    assert lab[0] > 0.0 and lab[0] < 100.0


def test_colors_to_lab_shape():
    lab = colors_to_lab(["#000000", "#ffffff", "#f7768e"])
    assert lab.shape == (3, 3)


def test_colors_to_lab_empty():
    with pytest.raises(ValueError):
        colors_to_lab([])
