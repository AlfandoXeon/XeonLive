from __future__ import annotations

import argparse
import ctypes
import os
import sys
from pathlib import Path

from xeonlive import XeonLiveApp
from xeonlive.config import AppConfig
from xeonlive.paths import get_resource_path


def _ensure_stdio_streams() -> None:
    """Prevent Werkzeug/Flask crashes when packaged with PyInstaller --windowed."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def _set_windows_app_id() -> None:
    """Ensure Windows taskbar displays the XeonLive app icon instead of Python's default."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("XeonLive.LanFileServer.1")
    except Exception:
        pass


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="XeonLive Local File Sharing Server")
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path ke file config.json (default: config.json di folder aplikasi).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Override port server dari config.json (khusus mode --cli).",
    )
    parser.add_argument(
        "--no-autostart",
        action="store_true",
        help="Buka jendela GUI tanpa langsung menyalakan server.",
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Jalankan langsung di terminal tanpa antarmuka GUI.",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Jalankan Flask dalam mode debug (khusus mode --cli).",
    )
    return parser.parse_args()


def run_cli(args: argparse.Namespace) -> int:
    config = AppConfig.from_file(args.config)
    if args.port is not None:
        config = AppConfig(
            app_name=config.app_name,
            host=config.host,
            port=args.port,
            share_path=config.share_path,
            upload_path=config.upload_path,
            auto_create_dirs=config.auto_create_dirs,
            show_hidden_files=config.show_hidden_files,
            max_upload_mb=config.max_upload_mb,
            log_file=config.log_file,
            max_log_entries=config.max_log_entries,
        )

    server = XeonLiveApp(config)
    server.run(debug=args.debug)
    return 0


def run_gui(args: argparse.Namespace) -> int:
    _ensure_stdio_streams()
    _set_windows_app_id()

    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from xeonlive.desktop.main_window import XeonLiveMainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("XeonLive")

    for candidate in (
        get_resource_path("xeonlive", "static", "img", "icon.png"),
        get_resource_path("icon", "icon.png"),
        get_resource_path("icon", "icon.ico"),
    ):
        if candidate.exists():
            app.setWindowIcon(QIcon(str(candidate)))
            break

    window = XeonLiveMainWindow(config_path=args.config, auto_start=not args.no_autostart)
    window.show()
    return app.exec()


def main() -> int:
    args = parse_args()
    if args.cli:
        return run_cli(args)
    return run_gui(args)


if __name__ == "__main__":
    raise SystemExit(main())
