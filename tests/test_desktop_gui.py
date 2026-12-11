from __future__ import annotations

import json
import os
import socket
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from xeonlive.config import AppConfig
from xeonlive.desktop.log_viewer import LogViewerDialog
from xeonlive.desktop.main_window import XeonLiveMainWindow
from xeonlive.desktop.qr_generator import QrCodeRenderer
from xeonlive.desktop.server_runner import ServerRunner
from xeonlive.models import ActivityLogger


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class DesktopGuiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._app = QApplication.instance() or QApplication([])

    @classmethod
    def tearDownClass(cls) -> None:
        if cls._app is not None:
            cls._app.processEvents()

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base_dir = Path(self._tmp.name)
        self.share_dir = self.base_dir / "share"
        self.upload_dir = self.base_dir / "upload"
        self.share_dir.mkdir()
        self.upload_dir.mkdir()
        self.port = _find_free_port()

        self.config_file = self.base_dir / "config.json"
        self.config_file.write_text(
            json.dumps(
                {
                    "app_name": "XeonLive",
                    "host": "127.0.0.1",
                    "port": self.port,
                    "share_path": str(self.share_dir),
                    "upload_path": str(self.upload_dir),
                    "auto_create_dirs": True,
                    "show_hidden_files": False,
                    "max_upload_mb": 100,
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_config_save_and_reload(self) -> None:
        cfg = AppConfig(
            app_name="XeonLive",
            host="127.0.0.1",
            port=9091,
            share_path=self.share_dir,
            upload_path=self.upload_dir,
            auto_create_dirs=True,
            show_hidden_files=True,
            max_upload_mb=2048,
        )
        cfg.save_to_file(self.config_file)
        reloaded = AppConfig.from_file(self.config_file)
        self.assertEqual(reloaded.port, 9091)
        self.assertTrue(reloaded.show_hidden_files)
        self.assertEqual(reloaded.max_upload_mb, 2048)

    def test_qr_renderer_produces_valid_pixmap(self) -> None:
        pixmap = QrCodeRenderer.render_pixmap("http://192.168.1.10:8080", size_px=220)
        self.assertFalse(pixmap.isNull())
        self.assertEqual(pixmap.width(), 220)
        self.assertEqual(pixmap.height(), 220)

    def test_server_runner_start_and_stop(self) -> None:
        cfg = AppConfig.from_file(self.config_file)
        runner = ServerRunner()
        runner.start(cfg)
        try:
            self.assertTrue(runner.is_running)
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/info", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                payload = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(payload["app_name"], "XeonLive")
                self.assertEqual(payload["port"], self.port)
        finally:
            runner.stop()
            self.assertFalse(runner.is_running)

    def test_main_window_initializes_qr_and_config_form(self) -> None:
        window = XeonLiveMainWindow(config_path=self.config_file, auto_start=False)
        try:
            self.assertEqual(window._port_spin.value(), self.port)
            self.assertEqual(window._share_path_input.text(), str(self.share_dir.resolve()))
            self.assertEqual(window._upload_path_input.text(), str(self.upload_dir.resolve()))
            self.assertFalse(window._qr_label.pixmap().isNull())
            self.assertIn(f":{self.port}", window._active_url_label.text())

            # Changing port in spinbox should dynamically update URL & QR
            window._port_spin.setValue(9095)
            self.assertIn(":9095", window._active_url_label.text())
            self.assertFalse(window._qr_label.pixmap().isNull())
        finally:
            window.close()

    def test_main_window_autostarts_server_by_default_with_loading_alert(self) -> None:
        window = XeonLiveMainWindow(config_path=self.config_file)
        try:
            # Immediately after creation, loading alert is active
            self.assertEqual(window._startup_alert.property("state"), "loading")
            self.assertIn("Sedang membuka server", window._startup_alert_text.text())
            self.assertEqual(window._status_badge.text(), "Memulai...")

            # Allow singleShot(120ms) timer to fire
            deadline = time.monotonic() + 2.0
            while not window._server_runner.is_running and time.monotonic() < deadline:
                self._app.processEvents()
                time.sleep(0.03)

            self.assertTrue(window._server_runner.is_running)
            self.assertEqual(window._status_badge.text(), "Berjalan")
            self.assertEqual(window._startup_alert.property("state"), "ready")
        finally:
            window.close()
            self.assertFalse(window._server_runner.is_running)

    def test_log_viewer_dialog_displays_and_filters_entries(self) -> None:
        log_path = self.base_dir / "log.json"
        logger = ActivityLogger(log_path)
        logger.log(
            event="upload",
            client_ip="192.168.100.40",
            method="POST",
            path="/api/upload",
            detail="Mengunggah file: footage.mp4 (5.0 MB)",
            filename="footage.mp4",
            status_code=201,
        )
        logger.log(
            event="download",
            client_ip="192.168.100.41",
            method="GET",
            path="/api/download/share/promo.mp4",
            detail="Mengunduh file: promo.mp4",
            filename="promo.mp4",
            status_code=200,
        )

        dialog = LogViewerDialog(log_path)
        try:
            self.assertEqual(dialog._table.rowCount(), 2)
            # Filter by event "upload"
            upload_idx = dialog._event_combo.findData("upload")
            dialog._event_combo.setCurrentIndex(upload_idx)
            self.assertEqual(dialog._table.rowCount(), 1)
            self.assertEqual(dialog._table.item(0, 3).text(), "footage.mp4")

            # Reset filter & search by IP
            dialog._event_combo.setCurrentIndex(0)
            dialog._search_input.setText("192.168.100.41")
            self.assertEqual(dialog._table.rowCount(), 1)
            self.assertEqual(dialog._table.item(0, 3).text(), "promo.mp4")
        finally:
            dialog.close()


if __name__ == "__main__":
    unittest.main()
