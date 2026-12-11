from __future__ import annotations

import threading
from datetime import datetime

from PySide6.QtCore import QObject, Signal
from werkzeug.serving import BaseWSGIServer, make_server

from xeonlive import XeonLiveApp
from xeonlive.config import AppConfig


class ServerRunner(QObject):
    """Runs the XeonLive Flask WSGI server on a background thread with clean shutdown."""

    started = Signal(int)
    stopped = Signal()
    error_occurred = Signal(str)
    log_message = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._server: BaseWSGIServer | None = None
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._running = False

    @property
    def is_running(self) -> bool:
        with self._lock:
            return self._running

    def start(self, config: AppConfig) -> None:
        with self._lock:
            if self._running:
                return

        try:
            config.ensure_directories()
            app_wrapper = XeonLiveApp(config)
            app_wrapper.activity_logger.add_listener(
                lambda record: self.log_message.emit(record.format_line())
            )
            wsgi_server = make_server(
                config.host,
                config.port,
                app_wrapper.flask_app,
                threaded=True,
            )
        except OSError as exc:
            self._emit_log(f"Gagal membuka port {config.port}: {exc}")
            self.error_occurred.emit(
                f"Port {config.port} tidak dapat digunakan ({exc.strerror or exc}). Coba ganti ke port lain."
            )
            return
        except Exception as exc:  # pragma: no cover - defensive guard
            self._emit_log(f"Gagal memulai server: {exc}")
            self.error_occurred.emit(f"Gagal memulai server: {exc}")
            return

        with self._lock:
            self._server = wsgi_server
            self._running = True

        self._thread = threading.Thread(
            target=self._serve,
            args=(wsgi_server, config.port),
            name="XeonLiveHTTPServer",
            daemon=True,
        )
        self._thread.start()
        self._emit_log(f"Server berjalan pada {config.host}:{config.port}")
        self.started.emit(config.port)

    def stop(self) -> None:
        with self._lock:
            server = self._server
            thread = self._thread
            if not self._running or server is None:
                return

        self._emit_log("Menghentikan server...")
        try:
            server.shutdown()
            server.server_close()
        except OSError:
            pass

        if thread is not None and thread.is_alive():
            thread.join(timeout=3.0)

        with self._lock:
            self._server = None
            self._thread = None
            self._running = False

        self._emit_log("Server dihentikan.")
        self.stopped.emit()

    def _serve(self, server: BaseWSGIServer, port: int) -> None:
        try:
            server.serve_forever(poll_interval=0.25)
        except Exception as exc:  # pragma: no cover
            self._emit_log(f"Error server pada port {port}: {exc}")
            self.error_occurred.emit(str(exc))
        finally:
            with self._lock:
                self._running = False
                self._server = None

    def _emit_log(self, message: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        self.log_message.emit(f"[{stamp}] {message}")
