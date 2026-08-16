from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from palette_picker.ghostty import convert_all

# The canonical upstream Ghostty syncs its themes from weekly (see
# dev/ghostty-themes-research.md). The theme files live in the repo's ghostty/
# subdirectory.
GHOSTTY_UPSTREAM = "https://github.com/mbadolato/iTerm2-Color-Schemes.git"
GHOSTTY_THEMES_SUBDIR = "ghostty"

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CACHE = _PROJECT_ROOT / "dev" / "catalogs"

_DEPTH = 1


class CatalogMissingError(ValueError):
    """Raised when a cached catalog is requested but has not been fetched."""


def _xdg_cache_root() -> Path:
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "palette-picker" / "catalogs"


def cache_root(cache: str | Path | None = None) -> Path:
    """Resolve the catalog cache directory.

    Precedence: explicit ``cache``, then ``PALETTE_PICKER_CACHE``, then the
    in-repo ``dev/catalogs`` when the source tree is writable (development),
    finally ``$XDG_CACHE_HOME/palette-picker/catalogs`` (or
    ``~/.cache/palette-picker/catalogs``) for installed use (e.g. the read-only
    nix store).
    """
    if cache is not None:
        return Path(cache)
    env = os.environ.get("PALETTE_PICKER_CACHE")
    if env:
        return Path(env)
    if os.access(_PROJECT_ROOT, os.W_OK):
        return _PROJECT_ROOT / "dev" / "catalogs"
    return _xdg_cache_root()


def catalog_dirs(cache: str | Path | None = None, name: str = "ghostty") -> tuple[Path, Path]:
    """Return (git_clone_dir, themes_json_dir) for a named catalog under the cache."""
    root = cache_root(cache)
    return root / name / "git", root / name / "themes"


def has_catalog(cache: str | Path | None = None, name: str = "ghostty") -> bool:
    """True if the cached catalog already has converted palette JSON files."""
    _, themes = catalog_dirs(cache, name)
    return any(themes.glob("*.json"))


def _clone_or_pull(git_dir: Path) -> None:
    if not (git_dir / ".git").is_dir():
        git_dir.parent.mkdir(parents=True, exist_ok=True)
        _run(
            [
                "git",
                "clone",
                "--depth",
                str(_DEPTH),
                "--single-branch",
                GHOSTTY_UPSTREAM,
                str(git_dir),
            ]
        )
    else:
        _run(
            [
                "git",
                "-C",
                str(git_dir),
                "fetch",
                "--depth",
                str(_DEPTH),
                "--force",
                "origin",
                "HEAD",
            ]
        )
        _run(["git", "-C", str(git_dir), "reset", "--hard", "FETCH_HEAD"])


def _convert(git_dir: Path, themes_dir: Path, include_ui: bool) -> None:
    source = git_dir / GHOSTTY_THEMES_SUBDIR
    convert_all(source, themes_dir, include_ui=include_ui, skip_invalid=True)


def ensure_catalog(
    cache: str | Path | None = None,
    name: str = "ghostty",
    *,
    update: bool = False,
    include_ui: bool = False,
) -> Path:
    """Return the JSON repository dir for a named catalog, fetching it if needed.

    With ``update=True`` the upstream repo is cloned (or pulled and the catalog
    reconverted). Otherwise an already-cached catalog is reused; one is built
    from a stale clone if its JSON output is missing; else CatalogMissingError.
    """
    git_dir, themes = catalog_dirs(cache, name)
    if update:
        _clone_or_pull(git_dir)
        _convert(git_dir, themes, include_ui)
    elif has_catalog(cache, name):
        pass
    elif (git_dir / ".git").is_dir():
        _convert(git_dir, themes, include_ui)
    else:
        raise CatalogMissingError(
            f"no cached catalog '{name}' in {cache_root(cache)}; "
            "run 'palette-picker --ghostty-import --catalog --update' to fetch it"
        )
    return themes


def _run(command: list[str]) -> None:
    if shutil.which("git") is None:
        raise RuntimeError("git is required to fetch catalogs")
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"command failed ({result.returncode}): {' '.join(command)}\n{result.stderr.strip()}"
        )
