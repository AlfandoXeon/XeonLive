from __future__ import annotations

import sys
from pathlib import Path


def is_frozen() -> bool:
    """Return True when running inside a PyInstaller frozen bundle."""
    return bool(getattr(sys, "frozen", False))


def get_bundle_dir() -> Path:
    """Return directory containing bundled read-only assets (templates, static, icons)."""
    if is_frozen():
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass).resolve()
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_app_dir() -> Path:
    """Return writable directory next to the executable (or project root in dev)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_resource_path(*parts: str) -> Path:
    """Resolve a bundled resource path, falling back to app_dir if needed."""
    bundle_candidate = get_bundle_dir().joinpath(*parts)
    if bundle_candidate.exists():
        return bundle_candidate
    return get_app_dir().joinpath(*parts)
