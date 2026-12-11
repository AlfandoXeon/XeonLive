from __future__ import annotations

import json
import os
import threading
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class ActivityRecord:
    """Structured audit log entry saved to log.json."""

    timestamp: str
    event: str
    client_ip: str
    method: str
    path: str
    detail: str
    filename: str = ""
    status_code: int = 200
    user_agent: str = ""

    def format_line(self) -> str:
        time_only = self.timestamp.split("T")[-1][:8] if "T" in self.timestamp else self.timestamp
        return f"[{time_only}] [{self.event.upper()}] {self.client_ip} - {self.detail}"


LogListener = Callable[[ActivityRecord], None]


class ActivityLogger:
    """Thread-safe JSON activity logger for tracking IP access, uploads, and downloads."""

    def __init__(self, log_file: Path, *, max_entries: int = 1000) -> None:
        self._log_file = log_file.expanduser().resolve()
        self._max_entries = max(1, max_entries)
        self._lock = threading.Lock()
        self._listeners: list[LogListener] = []
        self._ensure_file()

    @property
    def log_file(self) -> Path:
        return self._log_file

    def add_listener(self, listener: LogListener) -> None:
        with self._lock:
            if listener not in self._listeners:
                self._listeners.append(listener)

    def remove_listener(self, listener: LogListener) -> None:
        with self._lock:
            if listener in self._listeners:
                self._listeners.remove(listener)

    def log(
        self,
        *,
        event: str,
        client_ip: str,
        method: str,
        path: str,
        detail: str,
        filename: str = "",
        status_code: int = 200,
        user_agent: str = "",
    ) -> ActivityRecord:
        record = ActivityRecord(
            timestamp=datetime.now().isoformat(timespec="seconds"),
            event=event,
            client_ip=client_ip or "unknown",
            method=method,
            path=path,
            detail=detail,
            filename=filename,
            status_code=status_code,
            user_agent=(user_agent or "")[:200],
        )

        with self._lock:
            entries = self._read_entries_unlocked()
            entries.append(asdict(record))
            if len(entries) > self._max_entries:
                entries = entries[-self._max_entries :]
            self._write_entries_unlocked(entries)
            listeners = list(self._listeners)

        for listener in listeners:
            try:
                listener(record)
            except Exception:
                # Never let a UI listener break an HTTP request.
                pass

        return record

    def read_all(self) -> list[dict[str, object]]:
        with self._lock:
            return self._read_entries_unlocked()

    def clear(self) -> None:
        with self._lock:
            self._write_entries_unlocked([])

    def _ensure_file(self) -> None:
        self._log_file.parent.mkdir(parents=True, exist_ok=True)
        if not self._log_file.exists():
            self._write_entries_unlocked([])

    def _read_entries_unlocked(self) -> list[dict[str, object]]:
        if not self._log_file.exists():
            return []
        try:
            with self._log_file.open("r", encoding="utf-8-sig") as handle:
                data = json.load(handle)
                if isinstance(data, list):
                    return data
        except (OSError, json.JSONDecodeError):
            pass
        return []

    def _write_entries_unlocked(self, entries: list[dict[str, object]]) -> None:
        self._log_file.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self._log_file.with_suffix(f"{self._log_file.suffix}.tmp")
        with tmp_path.open("w", encoding="utf-8") as handle:
            json.dump(entries, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.replace(tmp_path, self._log_file)
