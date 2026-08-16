import json

import pytest

from palette_picker.io import load_palette, load_repository, load_target

HEX = ["#f7768e", "#9ece6a", "#7aa2f7"]


def _write_json(path, obj):
    path.write_text(json.dumps(obj))


def test_load_palette_bare_list(tmp_path):
    p = tmp_path / "tokyo.json"
    _write_json(p, HEX)
    assert load_palette(p) == {"name": "tokyo", "colors": HEX}


def test_load_palette_object_schema(tmp_path):
    p = tmp_path / "rose-pine.json"
    _write_json(p, {"name": "Rose Pine", "colors": HEX, "background": "#191724"})
    loaded = load_palette(p)
    assert loaded["colors"] == HEX
    assert "name" in loaded


def test_load_target_same_schema(tmp_path):
    p = tmp_path / "target.json"
    _write_json(p, HEX)
    assert load_target(p)["colors"] == HEX


def test_load_repository_sorted(tmp_path):
    for name in ["beta.json", "alpha.json", "gamma.json"]:
        _write_json(tmp_path / name, HEX)
    palettes = load_repository(tmp_path)
    assert [p["name"] for p in palettes] == ["alpha", "beta", "gamma"]


def test_load_repository_mixed_schemas(tmp_path):
    _write_json(tmp_path / "a.json", HEX)
    _write_json(tmp_path / "b.json", {"colors": HEX[:2]})
    palettes = load_repository(tmp_path)
    assert len(palettes) == 2
    assert palettes[1]["colors"] == HEX[:2]


def test_load_palette_named_colors_dict(tmp_path):
    p = tmp_path / "botw.json"
    _write_json(
        p,
        {
            "champions_tunic_blue": "#00A3E0",
            "hyrule_field_green": "#6B8E23",
            "silent_princess_petal": "#88C7DC",
        },
    )
    loaded = load_palette(p)
    assert loaded == {
        "name": "botw",
        "colors": ["#00A3E0", "#6B8E23", "#88C7DC"],
    }


def test_load_palette_object_schema_with_named_color_map(tmp_path):
    p = tmp_path / "rose-pine.json"
    _write_json(p, {"name": "Rose Pine", "colors": {"base": "#191724", "text": "#e0def4"}})
    loaded = load_palette(p)
    assert loaded["name"] == "Rose Pine"
    assert loaded["colors"] == ["#191724", "#e0def4"]


def test_load_palette_uses_object_name(tmp_path):
    p = tmp_path / "file.json"
    _write_json(p, {"name": "Custom Name", "colors": HEX})
    assert load_palette(p)["name"] == "Custom Name"


def test_load_palette_missing_colors_key(tmp_path):
    p = tmp_path / "bad.json"
    _write_json(p, {"name": "x"})
    with pytest.raises(ValueError, match="invalid hex"):
        load_palette(p)


def test_load_palette_empty_colors(tmp_path):
    p = tmp_path / "empty.json"
    _write_json(p, [])
    with pytest.raises(ValueError, match="empty"):
        load_palette(p)


def test_load_repository_empty_directory(tmp_path):
    with pytest.raises(ValueError, match="no \\*.json"):
        load_repository(tmp_path)


def test_load_repository_not_a_directory(tmp_path):
    f = tmp_path / "file.json"
    f.write_text("[]")
    with pytest.raises(ValueError, match="not a directory"):
        load_repository(f)
