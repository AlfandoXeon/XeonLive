from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from xeonlive.paths import get_app_dir, is_frozen


DEFAULT_CONFIG_FILENAME = "config.json"


@dataclass(frozen=True)
class AppConfig:
    """Immutable application configuration loaded from config.json."""

    app_name: str
    host: str
    port: int
    share_path: Path
    upload_path: Path
    auto_create_dirs: bool = True
    show_hidden_files: bool = False
    max_upload_mb: int = 4096
    log_file: Path = Path("log.json")
    max_log_entries: int = 1000

    @property
    def max_content_length(self) -> int | None:
        if self.max_upload_mb <= 0:
            return None
        return self.max_upload_mb * 1024 * 1024

    def ensure_directories(self) -> None:
        if not self.auto_create_dirs:
            return
        self.share_path.mkdir(parents=True, exist_ok=True)
        self.upload_path.mkdir(parents=True, exist_ok=True)

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "app_name": self.app_name,
            "port": self.port,
            "share_path": str(self.share_path),
            "upload_path": str(self.upload_path),
            "max_upload_mb": self.max_upload_mb,
        }

    def to_file_dict(self) -> dict[str, Any]:
        return {
            "app_name": self.app_name,
            "host": self.host,
            "port": self.port,
            "share_path": str(self.share_path),
            "upload_path": str(self.upload_path),
            "auto_create_dirs": self.auto_create_dirs,
            "show_hidden_files": self.show_hidden_files,
            "max_upload_mb": self.max_upload_mb,
            "log_file": str(self.log_file),
            "max_log_entries": self.max_log_entries,
        }

    def save_to_file(self, config_path: Path | str | None = None) -> Path:
        self._parse_port(self.port)
        if self.max_upload_mb < 0:
            raise ValueError("Batas upload tidak boleh negatif.")
        resolved_path = self._resolve_config_path(config_path)
        self.ensure_directories()
        with resolved_path.open("w", encoding="utf-8") as handle:
            json.dump(self.to_file_dict(), handle, indent=2)
            handle.write("\n")
        return resolved_path

    @classmethod
    def from_file(cls, config_path: Path | str | None = None) -> "AppConfig":
        resolved_path = cls._resolve_config_path(config_path)
        raw: dict[str, Any] = {}
        config_exists = resolved_path.exists()
        if config_exists:
            with resolved_path.open("r", encoding="utf-8-sig") as handle:
                raw = json.load(handle)

        app_name = str(raw.get("app_name", "XeonLive")).strip() or "XeonLive"
        host = str(raw.get("host", "0.0.0.0")).strip() or "0.0.0.0"
        port = cls._parse_port(raw.get("port", 8080))
        default_share = (get_app_dir() / "share") if is_frozen() else Path(r"E:\kontenn\video endorse")
        default_upload = (get_app_dir() / "uploads") if is_frozen() else Path(r"E:\kontenn\mentahan bahann")
        share_path = Path(raw.get("share_path", str(default_share))).expanduser().resolve()
        upload_path = Path(raw.get("upload_path", str(default_upload))).expanduser().resolve()
        auto_create_dirs = bool(raw.get("auto_create_dirs", True))
        show_hidden_files = bool(raw.get("show_hidden_files", False))
        max_upload_mb = int(raw.get("max_upload_mb", 4096))
        raw_log_file = Path(str(raw.get("log_file", "log.json"))).expanduser()
        if not raw_log_file.is_absolute():
            raw_log_file = (resolved_path.parent / raw_log_file).resolve()
        else:
            raw_log_file = raw_log_file.resolve()
        max_log_entries = max(1, int(raw.get("max_log_entries", 1000)))

        if auto_create_dirs:
            share_path = cls._ensure_or_fallback(share_path, get_app_dir() / "share")
            upload_path = cls._ensure_or_fallback(upload_path, get_app_dir() / "uploads")

        config = cls(
            app_name=app_name,
            host=host,
            port=port,
            share_path=share_path,
            upload_path=upload_path,
            auto_create_dirs=auto_create_dirs,
            show_hidden_files=show_hidden_files,
            max_upload_mb=max_upload_mb,
            log_file=raw_log_file,
            max_log_entries=max_log_entries,
        )
        if not config_exists and is_frozen():
            try:
                config.save_to_file(resolved_path)
            except OSError:
                pass
        return config

    @staticmethod
    def _ensure_or_fallback(preferred: Path, fallback: Path) -> Path:
        try:
            preferred.mkdir(parents=True, exist_ok=True)
            return preferred
        except OSError:
            fallback.mkdir(parents=True, exist_ok=True)
            return fallback.resolve()

    @staticmethod
    def _resolve_config_path(config_path: Path | str | None) -> Path:
        if config_path is not None:
            return Path(config_path).expanduser().resolve()
        return get_app_dir() / DEFAULT_CONFIG_FILENAME

    @staticmethod
    def _parse_port(value: Any) -> int:
        port = int(value)
        if not (1 <= port <= 65535):
            raise ValueError(f"Port must be between 1 and 65535, got {port}")
        return port
