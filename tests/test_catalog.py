import json
import subprocess
from pathlib import Path

import pytest

from palette_picker import catalog
from palette_picker.catalog import CatalogMissingError, ensure_catalog, has_catalog
from palette_picker.ghostty import main as ghostty_main
from palette_picker.io import load_repository


def _theme_text(name):
    lines = [f"palette = {i}=#0{i:x}0000" for i in range(16)]
    lines.append("background = #101010")
    return "\n".join(lines) + "\n"


def _git(repo, *args):
    subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )


def _make_upstream(tmp_path, *themes):
    repo = tmp_path / "upstream"
    repo.mkdir()
    themes_dir = repo / catalog.GHOSTTY_THEMES_SUBDIR
    themes_dir.mkdir()
    for name in themes:
        (themes_dir / name).write_text(_theme_text(name))
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "themes")
    return repo


def _point_upstream(monkeypatch, repo):
    monkeypatch.setattr(catalog, "GHOSTTY_UPSTREAM", str(repo))


def test_ensure_catalog_clones_and_converts(tmp_path, monkeypatch):
    upstream = _make_upstream(tmp_path, "Alpha", "Beta")
    _point_upstream(monkeypatch, upstream)
    cache = tmp_path / "cache"

    themes = ensure_catalog(cache, update=True)

    assert themes == cache / "ghostty" / "themes"
    assert has_catalog(cache)
    names = [p["name"] for p in load_repository(themes)]
    assert names == ["Alpha", "Beta"]


def test_ensure_catalog_reuses_existing_without_update(tmp_path, monkeypatch):
    upstream = _make_upstream(tmp_path, "Alpha")
    _point_upstream(monkeypatch, upstream)
    cache = tmp_path / "cache"
    ensure_catalog(cache, update=True)

    def _boom(*args, **kwargs):
        raise AssertionError("should not hit the network when a catalog exists")

    monkeypatch.setattr(catalog, "_clone_or_pull", _boom)
    ensure_catalog(cache)
    assert has_catalog(cache)


def test_ensure_catalog_update_pulls_new_themes(tmp_path, monkeypatch):
    upstream = _make_upstream(tmp_path, "Alpha")
    _point_upstream(monkeypatch, upstream)
    cache = tmp_path / "cache"
    ensure_catalog(cache, update=True)

    (upstream / catalog.GHOSTTY_THEMES_SUBDIR / "Gamma").write_text(_theme_text("Gamma"))
    _git(upstream, "add", ".")
    _git(upstream, "commit", "-m", "add Gamma")

    ensure_catalog(cache, update=True)
    names = [p["name"] for p in load_repository(cache / "ghostty" / "themes")]
    assert names == ["Alpha", "Gamma"]


def test_ensure_catalog_builds_from_stale_clone(tmp_path, monkeypatch):
    upstream = _make_upstream(tmp_path, "Alpha")
    _point_upstream(monkeypatch, upstream)
    cache = tmp_path / "cache"
    ensure_catalog(cache, update=True)

    themes = cache / "ghostty" / "themes"
    for f in themes.glob("*.json"):
        f.unlink()

    assert not has_catalog(cache)
    ensure_catalog(cache)
    assert has_catalog(cache)


def test_cache_root_explicit_and_env(monkeypatch, tmp_path):
    explicit = tmp_path / "explicit"
    assert catalog.cache_root(explicit) == explicit

    cache = tmp_path / "env"
    monkeypatch.setenv("PALETTE_PICKER_CACHE", str(cache))
    assert catalog.cache_root() == cache


def test_cache_root_in_repo_when_writable(monkeypatch, tmp_path):
    monkeypatch.setattr(catalog, "_PROJECT_ROOT", tmp_path)
    assert catalog.cache_root() == tmp_path / "dev" / "catalogs"


def test_cache_root_xdg_fallback_when_readonly(monkeypatch, tmp_path):
    monkeypatch.delenv("PALETTE_PICKER_CACHE", raising=False)
    monkeypatch.setattr(catalog, "_PROJECT_ROOT", tmp_path / "readonly-store")
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    assert catalog.cache_root() == tmp_path / "xdg" / "palette-picker" / "catalogs"


def test_cache_root_xdg_fallback_default_home(monkeypatch, tmp_path):
    monkeypatch.delenv("PALETTE_PICKER_CACHE", raising=False)
    monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
    monkeypatch.setattr(catalog, "_PROJECT_ROOT", tmp_path / "readonly-store")
    assert catalog.cache_root() == Path.home() / ".cache" / "palette-picker" / "catalogs"


def test_ensure_catalog_missing_raises(tmp_path):
    with pytest.raises(CatalogMissingError):
        ensure_catalog(tmp_path / "empty-cache")


def test_catalog_skips_invalid_files(tmp_path, monkeypatch):
    upstream = _make_upstream(tmp_path, "Alpha")
    (upstream / catalog.GHOSTTY_THEMES_SUBDIR / "README").write_text("not a theme")
    _git(upstream, "add", ".")
    _git(upstream, "commit", "-m", "add README")
    _point_upstream(monkeypatch, upstream)

    themes = ensure_catalog(tmp_path / "cache", update=True)
    assert [p["name"] for p in load_repository(themes)] == ["Alpha"]


def test_ghostty_import_catalog_cli(tmp_path, monkeypatch, capsys):
    upstream = _make_upstream(tmp_path, "Alpha")
    _point_upstream(monkeypatch, upstream)
    cache = tmp_path / "cache"

    assert ghostty_main(["--catalog", "--update", "--cache", str(cache), "--quiet"]) == 0
    assert has_catalog(cache)

    out = tmp_path / "out"
    assert ghostty_main(["--catalog", "--cache", str(cache), "--out", str(out)]) == 0
    assert sorted(p.name for p in out.glob("*.json")) == ["Alpha.json"]
    assert "catalog ready" in capsys.readouterr().out


def test_ghostty_import_catalog_missing(tmp_path, capsys):
    assert ghostty_main(["--catalog", "--cache", str(tmp_path / "nope")]) == 1
    assert "no cached catalog" in capsys.readouterr().err


def test_ghostty_import_update_requires_catalog(tmp_path):
    with pytest.raises(SystemExit):
        ghostty_main(["--update", "--out", str(tmp_path / "out")])


def test_matcher_cli_defaults_to_cached_catalog(tmp_path, monkeypatch, capsys):
    from palette_picker.cli import main as cli_main

    upstream = _make_upstream(tmp_path, "Alpha")
    _point_upstream(monkeypatch, upstream)
    cache = tmp_path / "cache"
    ensure_catalog(cache, update=True)

    target = tmp_path / "target.json"
    target.write_text(json.dumps({"colors": [f"#0{i:x}0000" for i in range(16)]}))

    monkeypatch.setenv("PALETTE_PICKER_CACHE", str(cache))
    assert cli_main(["--target", str(target)]) == 0
    assert "Alpha" in capsys.readouterr().out
