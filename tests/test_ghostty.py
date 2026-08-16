import json

import pytest

from palette_picker.ghostty import (
    convert_all,
    locate_theme_dir,
    normalize_color,
    parse_theme_file,
    theme_colors,
    theme_to_json,
)

SAMPLE = """\
# Catppuccin Mocha (comment line)
palette = 0=#45475a
palette = 1=#f38ba8
palette = 0x2=#a6e3a1
palette = 0b11=#f9e2af
palette = 4=0000ff
palette = 5=#89b4fa
palette = 6=#94e2d5
palette = 7=#a6adc8
palette = 8=#585b70
palette = 9=#f37799
palette = 10=#89d88b
palette = 0o13=#ebd391
palette = 12=#74a8fc
palette = 13=#f2aede
palette = 14=#6bd7ca
palette = 15=#bac2de
background = #1e1e2e
foreground = #cdd6f4
cursor-color = black
cursor-text = "#1e1e2e"
selection-background = #585b70
selection-foreground = #cdd6f4
font-family = "JetBrains Mono"
"""


def _write_sample(tmp_path, name="sample"):
    p = tmp_path / name
    p.write_text(SAMPLE)
    return p


def test_parse_theme_file_comments_quotes_unknown_keys(tmp_path):
    parsed = parse_theme_file(_write_sample(tmp_path))
    assert "font-family" in parsed
    assert len(parsed["palette"]) == 16
    assert parsed["background"] == ["#1e1e2e"]
    assert parsed["cursor-text"] == ["#1e1e2e"]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("#1e1e2e", "#1E1E2E"),
        ("1e1e2e", "#1E1E2E"),
        ("black", "#000000"),
        ("White", "#FFFFFF"),
        ('"#cdd6f4"', "#CDD6F4"),
    ],
)
def test_normalize_color(value, expected):
    assert normalize_color(value) == expected


def test_normalize_color_invalid():
    with pytest.raises(ValueError):
        normalize_color("not-a-color")
    with pytest.raises(ValueError):
        normalize_color("#12345")


def test_theme_colors_ansi_only(tmp_path):
    parsed = parse_theme_file(_write_sample(tmp_path))
    colors = theme_colors(parsed)
    assert len(colors) == 16
    assert colors[0] == "#45475A"
    assert colors[2] == "#A6E3A1"
    assert colors[3] == "#F9E2AF"
    assert colors[11] == "#EBD391"


def test_theme_colors_index_formats(tmp_path):
    parsed = parse_theme_file(_write_sample(tmp_path))
    colors = theme_colors(parsed)
    assert colors[2] == "#A6E3A1"
    assert colors[3] == "#F9E2AF"
    assert colors[11] == "#EBD391"


def test_theme_colors_with_ui(tmp_path):
    parsed = parse_theme_file(_write_sample(tmp_path))
    colors = theme_colors(parsed, include_ui=True)
    assert len(colors) == 22
    assert colors[16] == "#1E1E2E"
    assert colors[17] == "#CDD6F4"
    assert colors[18] == "#000000"
    assert colors[21] == "#CDD6F4"


def test_theme_colors_warns_on_partial_palette(tmp_path):
    p = tmp_path / "partial"
    p.write_text("palette = 0=#000000\npalette = 1=#ffffff\n")
    with pytest.warns(UserWarning, match="indices 0-15"):
        colors = theme_colors(parse_theme_file(p), source="partial")
    assert colors == ["#000000", "#FFFFFF"]


def test_theme_to_json(tmp_path):
    theme = theme_to_json(_write_sample(tmp_path))
    assert theme["name"] == "sample"
    assert len(theme["colors"]) == 16
    assert all(c.startswith("#") for c in theme["colors"])


def test_convert_all(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    _write_sample(src, "alpha")
    _write_sample(src, "beta")
    out = tmp_path / "out"
    count = convert_all(src, out)
    assert count == 2
    files = sorted(p.name for p in out.glob("*.json"))
    assert files == ["alpha.json", "beta.json"]
    data = json.loads((out / "alpha.json").read_text())
    assert data["name"] == "alpha"
    assert len(data["colors"]) == 16


def test_convert_all_includes_ui_colors(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    _write_sample(src, "alpha")
    out = tmp_path / "out"
    convert_all(src, out, include_ui=True)
    data = json.loads((out / "alpha.json").read_text())
    assert len(data["colors"]) == 22


def test_convert_all_empty_source_ok(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    out = tmp_path / "out"
    assert convert_all(src, out) == 0


def test_locate_theme_dir_explicit(tmp_path):
    p = tmp_path / "themes"
    p.mkdir()
    assert locate_theme_dir(p) == p
    assert locate_theme_dir(tmp_path / "nope") is None


def test_convert_all_output_is_loadable_by_repository(tmp_path):
    from palette_picker.io import load_repository

    src = tmp_path / "src"
    src.mkdir()
    _write_sample(src, "alpha")
    _write_sample(src, "beta")
    out = tmp_path / "out"
    convert_all(src, out)
    palettes = load_repository(out)
    assert [p["name"] for p in palettes] == ["alpha", "beta"]
