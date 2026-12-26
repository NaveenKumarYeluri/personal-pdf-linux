"""Linux XDG Base Directory helpers for Personal PDF Suite."""

from __future__ import annotations

import os
from pathlib import Path

APP_DIR_NAME = "personal-pdf-suite"


def _xdg_base(env_var: str, fallback_rel: tuple[str, ...]) -> Path:
    """Resolve an XDG directory per spec: accept only non-empty absolute paths."""
    raw = os.environ.get(env_var, "").strip()
    if raw:
        candidate = Path(raw)
        if candidate.is_absolute():
            return candidate
    return Path.home().joinpath(*fallback_rel)


def xdg_config_dir(app_name: str = APP_DIR_NAME) -> Path:
    """Return the user config directory (``$XDG_CONFIG_HOME/<app>``)."""
    name = app_name.strip() if isinstance(app_name, str) and app_name.strip() else APP_DIR_NAME
    return _xdg_base("XDG_CONFIG_HOME", (".config",)) / name


def xdg_data_dir(app_name: str = APP_DIR_NAME) -> Path:
    """Return the user data directory (``$XDG_DATA_HOME/<app>``)."""
    name = app_name.strip() if isinstance(app_name, str) and app_name.strip() else APP_DIR_NAME
    return _xdg_base("XDG_DATA_HOME", (".local", "share")) / name


def xdg_cache_dir(app_name: str = APP_DIR_NAME) -> Path:
    """Return the user cache directory (``$XDG_CACHE_HOME/<app>``)."""
    name = app_name.strip() if isinstance(app_name, str) and app_name.strip() else APP_DIR_NAME
    return _xdg_base("XDG_CACHE_HOME", (".cache",)) / name


def ensure_app_dir(path: Path) -> Path:
    """Create the directory (and parents) if missing and return it."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_file_path(filename: str = "settings.json", app_name: str = APP_DIR_NAME) -> Path:
    """Return full path to a config file inside the XDG config directory."""
    clean = os.path.basename(filename.strip()) if isinstance(filename, str) else ""
    if not clean:
        raise ValueError("Config filename must be a non-empty string.")
    return xdg_config_dir(app_name) / clean


def recent_files_path(app_name: str = APP_DIR_NAME) -> Path:
    """Return path to the persisted recent-files JSON list."""
    return xdg_data_dir(app_name) / "recent_files.json"


def signatures_dir(app_name: str = APP_DIR_NAME) -> Path:
    """Return directory for persisted user signature PNGs."""
    return xdg_data_dir(app_name) / "signatures"


def thumbnails_cache_dir(app_name: str = APP_DIR_NAME) -> Path:
    """Return directory for cached page thumbnails."""
    return xdg_cache_dir(app_name) / "thumbnails"
