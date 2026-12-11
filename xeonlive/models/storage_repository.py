from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from xeonlive.models.file_entry import FileEntry


WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}

INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


class StorageError(Exception):
    """Base error for storage operations."""

    status_code = 400


class PathAccessError(StorageError):
    """Raised when a requested path escapes the configured root."""

    status_code = 403


class ResourceNotFoundError(StorageError):
    """Raised when a file or directory does not exist."""

    status_code = 404


class InvalidUploadError(StorageError):
    """Raised when an uploaded file or filename is invalid."""

    status_code = 400


class FileAlreadyExistsError(StorageError):
    """Raised when an uploaded filename already exists and overwrite/rename is not chosen."""

    status_code = 409

    def __init__(self, filename: str, suggested_name: str) -> None:
        super().__init__(f"File '{filename}' sudah ada di folder tujuan.")
        self.filename = filename
        self.suggested_name = suggested_name


class UploadableFile(Protocol):
    filename: str | None

    def save(self, dst: str | os.PathLike[str]) -> None: ...


@dataclass(frozen=True)
class DirectoryListing:
    workspace: str
    root_path: str
    current_path: str
    breadcrumbs: list[dict[str, str]]
    entries: list[FileEntry]
    total_folders: int
    total_files: int
    total_size_bytes: int

    def to_dict(self) -> dict[str, object]:
        return {
            "workspace": self.workspace,
            "root_path": self.root_path,
            "current_path": self.current_path,
            "breadcrumbs": self.breadcrumbs,
            "entries": [entry.to_dict() for entry in self.entries],
            "summary": {
                "folders": self.total_folders,
                "files": self.total_files,
                "total_size_bytes": self.total_size_bytes,
            },
        }


class FileStorageRepository:
    """Encapsulates safe filesystem browsing, resolution, and uploads per root."""

    def __init__(
        self,
        roots: dict[str, Path],
        *,
        show_hidden: bool = False,
    ) -> None:
        self._roots: dict[str, Path] = {
            key: path.expanduser().resolve() for key, path in roots.items()
        }
        self._show_hidden = show_hidden

    def get_root(self, workspace: str) -> Path:
        if workspace not in self._roots:
            raise ResourceNotFoundError(f"Workspace '{workspace}' tidak ditemukan.")
        return self._roots[workspace]

    def resolve_safe_path(self, workspace: str, relative_path: str = "") -> Path:
        root = self.get_root(workspace)
        cleaned = (relative_path or "").strip().replace("\\", "/").lstrip("/")
        if "\x00" in cleaned:
            raise PathAccessError("Path mengandung karakter tidak valid.")

        candidate = (root / cleaned).resolve()
        if not candidate.is_relative_to(root):
            raise PathAccessError("Akses keluar dari folder root tidak diizinkan.")
        return candidate

    def list_directory(
        self,
        workspace: str,
        relative_path: str = "",
        *,
        query: str = "",
        sort_by: str = "name",
        order: str = "asc",
    ) -> DirectoryListing:
        root = self.get_root(workspace)
        target_dir = self.resolve_safe_path(workspace, relative_path)

        if not target_dir.exists():
            raise ResourceNotFoundError("Folder tidak ditemukan.")
        if not target_dir.is_dir():
            raise StorageError("Target bukan merupakan folder.")

        entries: list[FileEntry] = []
        search_term = query.strip().lower()

        for child in target_dir.iterdir():
            if not self._show_hidden and child.name.startswith("."):
                continue
            if search_term and search_term not in child.name.lower():
                continue
            try:
                entries.append(FileEntry.from_path(child, root))
            except OSError:
                continue

        sorted_entries = self._sort_entries(entries, sort_by=sort_by, order=order)
        total_folders = sum(1 for item in sorted_entries if item.is_dir)
        total_files = len(sorted_entries) - total_folders
        total_size = sum(item.size_bytes for item in sorted_entries if not item.is_dir)

        current_rel = "" if target_dir == root else target_dir.relative_to(root).as_posix()
        return DirectoryListing(
            workspace=workspace,
            root_path=str(root),
            current_path=current_rel,
            breadcrumbs=self._build_breadcrumbs(current_rel),
            entries=sorted_entries,
            total_folders=total_folders,
            total_files=total_files,
            total_size_bytes=total_size,
        )

    def resolve_file(self, workspace: str, relative_path: str) -> Path:
        target = self.resolve_safe_path(workspace, relative_path)
        if not target.exists() or not target.is_file():
            raise ResourceNotFoundError("File tidak ditemukan.")
        return target

    def check_upload_conflict(
        self,
        raw_filename: str,
        *,
        workspace: str = "upload",
        subpath: str = "",
    ) -> tuple[bool, str, str]:
        """Return (exists, sanitized_name, suggested_unique_name)."""
        target_dir = self.resolve_safe_path(workspace, subpath)
        safe_name = self.sanitize_filename(raw_filename)
        candidate = target_dir / safe_name
        if not candidate.exists():
            return False, safe_name, safe_name
        suggested = self._resolve_unique_destination(target_dir, safe_name).name
        return True, safe_name, suggested

    def save_upload(
        self,
        upload_file: UploadableFile,
        *,
        workspace: str = "upload",
        subpath: str = "",
        on_conflict: str = "reject",
        custom_name: str | None = None,
    ) -> FileEntry:
        raw_name = (custom_name or "").strip() or (upload_file.filename if upload_file else "")
        if not upload_file or not raw_name:
            raise InvalidUploadError("File tidak memiliki nama.")

        if on_conflict not in {"reject", "rename"}:
            raise InvalidUploadError("Opsi penanganan konflik tidak valid.")

        root = self.get_root(workspace)
        target_dir = self.resolve_safe_path(workspace, subpath)
        target_dir.mkdir(parents=True, exist_ok=True)
        if not target_dir.is_dir():
            raise InvalidUploadError("Folder tujuan upload tidak valid.")

        safe_name = self.sanitize_filename(raw_name)
        candidate = target_dir / safe_name

        if candidate.exists():
            if on_conflict == "reject":
                suggested = self._resolve_unique_destination(target_dir, safe_name).name
                raise FileAlreadyExistsError(safe_name, suggested)
            destination = self._resolve_unique_destination(target_dir, safe_name)
        else:
            destination = candidate

        if not destination.resolve().is_relative_to(root):
            raise PathAccessError("Path tujuan upload tidak diizinkan.")

        upload_file.save(destination)
        return FileEntry.from_path(destination, root)

    def create_folder(self, workspace: str, parent_path: str, folder_name: str) -> FileEntry:
        root = self.get_root(workspace)
        parent_dir = self.resolve_safe_path(workspace, parent_path)
        if not parent_dir.exists() or not parent_dir.is_dir():
            raise ResourceNotFoundError("Folder induk tidak ditemukan.")

        safe_name = self.sanitize_filename(folder_name, allow_extension=False)
        new_dir = (parent_dir / safe_name).resolve()
        if not new_dir.is_relative_to(root):
            raise PathAccessError("Pembuatan folder di luar root tidak diizinkan.")
        if new_dir.exists():
            raise StorageError(f"Folder '{safe_name}' sudah ada.")

        new_dir.mkdir(parents=False, exist_ok=False)
        return FileEntry.from_path(new_dir, root)

    @staticmethod
    def sanitize_filename(raw_name: str, *, allow_extension: bool = True) -> str:
        # Take only the final path segment to strip client-supplied directories.
        base_name = Path(raw_name.replace("\\", "/")).name
        cleaned = INVALID_FILENAME_CHARS.sub("_", base_name).strip().strip(".")

        if not cleaned or cleaned in {".", ".."}:
            raise InvalidUploadError("Nama file tidak valid setelah sanitasi.")

        stem = Path(cleaned).stem if allow_extension else cleaned
        suffix = Path(cleaned).suffix if allow_extension else ""

        if stem.upper() in WINDOWS_RESERVED_NAMES:
            stem = f"_{stem}"

        result = f"{stem}{suffix}".strip()
        if not result:
            raise InvalidUploadError("Nama file kosong.")
        return result[:200]

    @staticmethod
    def _resolve_unique_destination(directory: Path, filename: str) -> Path:
        candidate = directory / filename
        if not candidate.exists():
            return candidate

        stem = candidate.stem
        suffix = candidate.suffix
        counter = 1
        while True:
            next_candidate = directory / f"{stem} ({counter}){suffix}"
            if not next_candidate.exists():
                return next_candidate
            counter += 1

    @staticmethod
    def _build_breadcrumbs(current_rel: str) -> list[dict[str, str]]:
        crumbs = [{"name": "Root", "path": ""}]
        if not current_rel:
            return crumbs

        accumulated: list[str] = []
        for part in current_rel.split("/"):
            if not part:
                continue
            accumulated.append(part)
            crumbs.append({"name": part, "path": "/".join(accumulated)})
        return crumbs

    @staticmethod
    def _sort_entries(
        entries: list[FileEntry],
        *,
        sort_by: str,
        order: str,
    ) -> list[FileEntry]:
        reverse = order.lower() == "desc"

        if sort_by == "size":
            key_fn = lambda item: (item.size_bytes, item.name.lower())
        elif sort_by == "modified":
            key_fn = lambda item: (item.modified_timestamp, item.name.lower())
        elif sort_by == "type":
            key_fn = lambda item: (item.media_kind, item.name.lower())
        else:
            key_fn = lambda item: item.name.lower()

        folders = sorted((item for item in entries if item.is_dir), key=key_fn, reverse=reverse)
        files = sorted((item for item in entries if not item.is_dir), key=key_fn, reverse=reverse)
        return folders + files
