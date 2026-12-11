from __future__ import annotations

import mimetypes
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


VIDEO_EXTENSIONS = {".mp4", ".webm", ".mov", ".mkv", ".m4v", ".avi", ".ogg"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".avif"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".oga", ".opus"}
DOCUMENT_EXTENSIONS = {".pdf", ".txt", ".md", ".csv", ".json", ".xml", ".log"}
ARCHIVE_EXTENSIONS = {".zip", ".rar", ".7z", ".tar", ".gz"}

PREVIEWABLE_VIDEO = {".mp4", ".webm", ".m4v", ".mov", ".ogg"}
PREVIEWABLE_IMAGE = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".avif"}
PREVIEWABLE_AUDIO = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".opus"}
PREVIEWABLE_TEXT = {".txt", ".md", ".csv", ".json", ".log"}


@dataclass(frozen=True)
class FileEntry:
    """Domain representation of a file or directory inside a managed storage root."""

    name: str
    relative_path: str
    is_dir: bool
    size_bytes: int
    modified_timestamp: float
    extension: str
    media_kind: str
    mime_type: str
    previewable: bool

    @classmethod
    def from_path(cls, path: Path, root: Path) -> "FileEntry":
        stat_result = path.stat()
        rel_path = path.relative_to(root).as_posix()
        is_dir = path.is_dir()

        if is_dir:
            return cls(
                name=path.name,
                relative_path=rel_path,
                is_dir=True,
                size_bytes=0,
                modified_timestamp=stat_result.st_mtime,
                extension="",
                media_kind="folder",
                mime_type="inode/directory",
                previewable=False,
            )

        ext = path.suffix.lower()
        mime_type, _ = mimetypes.guess_type(path.name)
        media_kind = cls._detect_media_kind(ext)
        previewable = cls._is_previewable(ext)

        return cls(
            name=path.name,
            relative_path=rel_path,
            is_dir=False,
            size_bytes=stat_result.st_size,
            modified_timestamp=stat_result.st_mtime,
            extension=ext.lstrip("."),
            media_kind=media_kind,
            mime_type=mime_type or "application/octet-stream",
            previewable=previewable,
        )

    @property
    def formatted_size(self) -> str:
        if self.is_dir:
            return "-"
        return format_bytes(self.size_bytes)

    @property
    def modified_iso(self) -> str:
        return datetime.fromtimestamp(self.modified_timestamp).strftime("%Y-%m-%d %H:%M")

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "relative_path": self.relative_path,
            "is_dir": self.is_dir,
            "size_bytes": self.size_bytes,
            "formatted_size": self.formatted_size,
            "modified_timestamp": self.modified_timestamp,
            "modified_label": self.modified_iso,
            "extension": self.extension,
            "media_kind": self.media_kind,
            "mime_type": self.mime_type,
            "previewable": self.previewable,
        }

    @staticmethod
    def _detect_media_kind(ext: str) -> str:
        if ext in VIDEO_EXTENSIONS:
            return "video"
        if ext in IMAGE_EXTENSIONS:
            return "image"
        if ext in AUDIO_EXTENSIONS:
            return "audio"
        if ext in DOCUMENT_EXTENSIONS:
            return "document"
        if ext in ARCHIVE_EXTENSIONS:
            return "archive"
        return "file"

    @staticmethod
    def _is_previewable(ext: str) -> bool:
        return (
            ext in PREVIEWABLE_VIDEO
            or ext in PREVIEWABLE_IMAGE
            or ext in PREVIEWABLE_AUDIO
            or ext in PREVIEWABLE_TEXT
            or ext == ".pdf"
        )


def format_bytes(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    units = ("KB", "MB", "GB", "TB")
    size = float(num_bytes)
    for unit in units:
        size /= 1024.0
        if size < 1024.0 or unit == units[-1]:
            return f"{size:.1f} {unit}"
    return f"{num_bytes} B"
