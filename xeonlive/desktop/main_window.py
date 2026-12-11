from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QCloseEvent, QDesktopServices, QGuiApplication, QIcon, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from xeonlive.config import AppConfig
from xeonlive.desktop.log_viewer import LogViewerDialog
from xeonlive.desktop.qr_generator import QrCodeRenderer
from xeonlive.desktop.server_runner import ServerRunner
from xeonlive.models import NetworkEndpoint, NetworkInfoProvider
from xeonlive.paths import get_resource_path


APP_STYLESHEET = """
QMainWindow, QDialog {
    background-color: #F3F6FA;
}

QMessageBox {
    background-color: #FFFFFF;
}

QMessageBox QLabel {
    color: #0F1F33;
}

QWidget {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
    color: #0F1F33;
}

QFrame#HeaderBar {
    background-color: #00529C;
    border: none;
}

QLabel#BrandMark {
    background-color: #FFFFFF;
    color: #00529C;
    font-weight: 800;
    font-size: 14px;
    border-radius: 10px;
    padding: 3px;
}

QLabel#BrandTitle {
    color: #FFFFFF;
    font-size: 18px;
    font-weight: 700;
}

QLabel#BrandSubtitle {
    color: #DCEAF8;
    font-size: 12px;
}

QLabel#StatusBadge {
    border-radius: 6px;
    padding: 5px 12px;
    font-weight: 700;
    font-size: 12px;
}

QLabel#StatusBadge[running="false"] {
    background-color: rgba(255, 255, 255, 0.16);
    color: #FFFFFF;
}

QLabel#StatusBadge[running="true"] {
    background-color: #E7F6EC;
    color: #14532D;
}

QLabel#StatusBadge[running="starting"] {
    background-color: #FFF6E5;
    color: #8A4B08;
}

QFrame#StartupAlert {
    border-radius: 10px;
    padding: 4px;
}

QFrame#StartupAlert[state="loading"] {
    background-color: #EAF2FB;
    border: 1px solid #9EC5F8;
}

QFrame#StartupAlert[state="ready"] {
    background-color: #E7F6EC;
    border: 1px solid #A7DEC0;
}

QLabel#StartupAlertText[state="loading"] {
    color: #003E78;
    font-weight: 600;
}

QLabel#StartupAlertText[state="ready"] {
    color: #14532D;
    font-weight: 600;
}

QProgressBar#StartupProgress {
    border: none;
    border-radius: 3px;
    background-color: #D2E3F7;
    max-height: 6px;
}

QProgressBar#StartupProgress::chunk {
    background-color: #0F6FE0;
    border-radius: 3px;
}

QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F7FAFD;
    border: none;
    selection-background-color: #DCEBFA;
    selection-color: #0F1F33;
}

QHeaderView::section {
    background-color: #EEF4FA;
    color: #0F1F33;
    font-weight: 700;
    padding: 8px 10px;
    border: none;
    border-bottom: 1px solid #D9E3EF;
}

QFrame.Card {
    background-color: #FFFFFF;
    border: 1px solid #D9E3EF;
    border-radius: 12px;
}

QLabel.SectionTitle {
    font-size: 15px;
    font-weight: 700;
    color: #0F1F33;
}

QLabel.HintLabel {
    font-size: 12px;
    color: #4A5E75;
}

QLabel#VirtualWarning {
    background-color: #FFF6E5;
    color: #8A4B08;
    border: 1px solid #F3D19C;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
}

QFrame#QrContainer {
    background-color: #FFFFFF;
    border: 1px solid #D9E3EF;
    border-radius: 10px;
}

QLabel#ActiveUrlLabel {
    font-size: 14px;
    font-weight: 700;
    color: #00529C;
    padding: 6px 10px;
    background-color: #EAF2FB;
    border-radius: 6px;
}

QLineEdit, QSpinBox, QComboBox {
    background-color: #FFFFFF;
    color: #0F1F33;
    border: 1px solid #C0D0E3;
    border-radius: 8px;
    padding: 7px 10px;
    min-height: 22px;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #0F1F33;
    border: 1px solid #C0D0E3;
    selection-background-color: #EAF2FB;
    selection-color: #00529C;
    outline: 0;
}

QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
    border: 2px solid #0F6FE0;
}

QPushButton {
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 600;
    min-height: 20px;
}

QPushButton#ToggleServerBtn[running="false"] {
    background-color: #FFFFFF;
    color: #00529C;
    border: none;
}

QPushButton#ToggleServerBtn[running="false"]:hover {
    background-color: #E6F0FC;
}

QPushButton#ToggleServerBtn[running="true"] {
    background-color: #C62828;
    color: #FFFFFF;
    border: none;
}

QPushButton#ToggleServerBtn[running="true"]:hover {
    background-color: #A61E1E;
}

QPushButton.PrimaryBtn {
    background-color: #00529C;
    color: #FFFFFF;
    border: none;
}

QPushButton.PrimaryBtn:hover {
    background-color: #003E78;
}

QPushButton.SecondaryBtn {
    background-color: #FFFFFF;
    color: #0F1F33;
    border: 1px solid #C0D0E3;
}

QPushButton.SecondaryBtn:hover {
    background-color: #F0F6FD;
    border-color: #0F6FE0;
}

QPushButton.HeaderOutlineBtn {
    background-color: rgba(255, 255, 255, 0.14);
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.45);
}

QPushButton.HeaderOutlineBtn:hover {
    background-color: rgba(255, 255, 255, 0.24);
}

QPlainTextEdit#LogView {
    background-color: #F8FAFD;
    border: 1px solid #D9E3EF;
    border-radius: 8px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 12px;
    color: #24384E;
}
"""


class XeonLiveMainWindow(QMainWindow):
    """PySide6 desktop controller window for configuring and running XeonLive."""

    def __init__(
        self,
        config_path: Path | None = None,
        *,
        auto_start: bool = True,
    ) -> None:
        super().__init__()
        self._config_path = config_path
        self._config = AppConfig.from_file(config_path)
        self._network_provider = NetworkInfoProvider()
        self._server_runner = ServerRunner(self)
        self._endpoints: list[NetworkEndpoint] = []
        self._log_dialog: LogViewerDialog | None = None
        self._alert_hide_timer = QTimer(self)
        self._alert_hide_timer.setSingleShot(True)
        self._alert_hide_timer.timeout.connect(self._hide_startup_alert)

        self.setWindowTitle(f"{self._config.app_name} - Kontrol Server LAN")
        self._icon_path = self._resolve_app_icon_path()
        if self._icon_path is not None:
            self.setWindowIcon(QIcon(str(self._icon_path)))
        self.setMinimumSize(880, 680)
        self.resize(960, 700)
        self.setStyleSheet(APP_STYLESHEET)

        self._build_ui()
        self._bind_signals()
        self._load_config_into_form(self._config)
        self._refresh_network_endpoints()
        self._update_server_status_ui(running=False)

        if auto_start:
            self._show_loading_alert("Sedang membuka server XeonLive, mohon tunggu...")
            self._append_log("Sedang membuka server otomatis...")
            QTimer.singleShot(120, self._start_server)
        else:
            self._append_log("Siap. Klik 'Mulai Server' untuk membagikan file ke jaringan lokal.")

    def _build_ui(self) -> None:
        root = QWidget(self)
        self.setCentralWidget(root)

        outer_layout = QVBoxLayout(root)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        outer_layout.addWidget(self._build_header())

        body_widget = QWidget(root)
        body_layout = QVBoxLayout(body_widget)
        body_layout.setContentsMargins(20, 16, 20, 18)
        body_layout.setSpacing(12)

        body_layout.addWidget(self._build_startup_alert())

        columns_layout = QHBoxLayout()
        columns_layout.setSpacing(16)
        columns_layout.addWidget(self._build_qr_card(), stretch=4)
        columns_layout.addWidget(self._build_config_card(), stretch=5)
        body_layout.addLayout(columns_layout, stretch=1)

        body_layout.addWidget(self._build_log_card())
        outer_layout.addWidget(body_widget, stretch=1)

    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("HeaderBar")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(20, 14, 20, 14)
        layout.setSpacing(12)

        mark = QLabel()
        mark.setObjectName("BrandMark")
        mark.setFixedSize(44, 44)
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if self._icon_path is not None:
            logo_pm = QPixmap(str(self._icon_path)).scaled(
                38,
                38,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            mark.setPixmap(logo_pm)
        else:
            mark.setText("XL")
        layout.addWidget(mark)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        title = QLabel(self._config.app_name)
        title.setObjectName("BrandTitle")
        subtitle = QLabel("Server Berbagi File Jaringan Lokal")
        subtitle.setObjectName("BrandSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        layout.addLayout(title_col)

        layout.addStretch(1)

        self._status_badge = QLabel("Berhenti")
        self._status_badge.setObjectName("StatusBadge")
        layout.addWidget(self._status_badge)

        self._toggle_server_btn = QPushButton("Mulai Server")
        self._toggle_server_btn.setObjectName("ToggleServerBtn")
        self._toggle_server_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self._toggle_server_btn)

        return header

    def _build_startup_alert(self) -> QFrame:
        alert = QFrame()
        alert.setObjectName("StartupAlert")
        alert.setProperty("state", "loading")
        alert.setVisible(False)

        layout = QVBoxLayout(alert)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(6)

        self._startup_alert_text = QLabel("Sedang membuka server XeonLive, mohon tunggu...")
        self._startup_alert_text.setObjectName("StartupAlertText")
        self._startup_alert_text.setProperty("state", "loading")
        layout.addWidget(self._startup_alert_text)

        self._startup_progress = QProgressBar()
        self._startup_progress.setObjectName("StartupProgress")
        self._startup_progress.setRange(0, 0)
        self._startup_progress.setTextVisible(False)
        layout.addWidget(self._startup_progress)

        self._startup_alert = alert
        return alert

    def _build_qr_card(self) -> QFrame:
        card = QFrame()
        card.setProperty("class", "Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        title = QLabel("Akses Cepat & QR Code")
        title.setProperty("class", "SectionTitle")
        layout.addWidget(title)

        ip_row = QHBoxLayout()
        ip_row.setSpacing(8)
        self._endpoint_combo = QComboBox()
        self._refresh_ip_btn = QPushButton("Segarkan")
        self._refresh_ip_btn.setProperty("class", "SecondaryBtn")
        self._refresh_ip_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        ip_row.addWidget(self._endpoint_combo, stretch=1)
        ip_row.addWidget(self._refresh_ip_btn)
        layout.addLayout(ip_row)

        self._virtual_warning = QLabel(
            "Alamat ini adalah adapter virtual (seperti VirtualBox) dan tidak dapat diakses dari HP."
        )
        self._virtual_warning.setObjectName("VirtualWarning")
        self._virtual_warning.setWordWrap(True)
        self._virtual_warning.setVisible(False)
        layout.addWidget(self._virtual_warning)

        qr_frame = QFrame()
        qr_frame.setObjectName("QrContainer")
        qr_frame.setFixedSize(228, 228)
        qr_frame.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        qr_frame_layout = QVBoxLayout(qr_frame)
        qr_frame_layout.setContentsMargins(12, 12, 12, 12)
        qr_frame_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._qr_label = QLabel()
        self._qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._qr_label.setFixedSize(200, 200)
        self._qr_label.setScaledContents(False)
        qr_frame_layout.addWidget(self._qr_label)
        layout.addWidget(qr_frame, alignment=Qt.AlignmentFlag.AlignHCenter)

        self._active_url_label = QLabel("")
        self._active_url_label.setObjectName("ActiveUrlLabel")
        self._active_url_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._active_url_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self._active_url_label)

        hint = QLabel("Pindai QR dengan kamera HP yang terhubung ke Wi-Fi yang sama.")
        hint.setProperty("class", "HintLabel")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setWordWrap(True)
        layout.addWidget(hint)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self._copy_url_btn = QPushButton("Salin Alamat")
        self._copy_url_btn.setProperty("class", "SecondaryBtn")
        self._copy_url_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self._open_browser_btn = QPushButton("Buka di Browser")
        self._open_browser_btn.setProperty("class", "PrimaryBtn")
        self._open_browser_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        btn_row.addWidget(self._copy_url_btn)
        btn_row.addWidget(self._open_browser_btn)
        layout.addLayout(btn_row)
        layout.addStretch(1)

        return card

    def _build_config_card(self) -> QFrame:
        card = QFrame()
        card.setProperty("class", "Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        title = QLabel("Konfigurasi Server")
        title.setProperty("class", "SectionTitle")
        layout.addWidget(title)

        hint = QLabel("Perubahan disimpan ke config.json. Folder upload bersifat privat (hanya menerima unggahan).")
        hint.setProperty("class", "HintLabel")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)

        # Share path
        grid.addWidget(QLabel("Folder Share"), 0, 0, 1, 2)
        self._share_path_input = QLineEdit()
        self._browse_share_btn = QPushButton("Pilih...")
        self._browse_share_btn.setProperty("class", "SecondaryBtn")
        self._browse_share_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        grid.addWidget(self._share_path_input, 1, 0)
        grid.addWidget(self._browse_share_btn, 1, 1)

        # Upload path
        grid.addWidget(QLabel("Folder Upload (Privat)"), 2, 0, 1, 2)
        self._upload_path_input = QLineEdit()
        self._browse_upload_btn = QPushButton("Pilih...")
        self._browse_upload_btn.setProperty("class", "SecondaryBtn")
        self._browse_upload_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        grid.addWidget(self._upload_path_input, 3, 0)
        grid.addWidget(self._browse_upload_btn, 3, 1)

        # Port & Max Upload
        port_row = QHBoxLayout()
        port_row.setSpacing(12)

        port_col = QVBoxLayout()
        port_col.setSpacing(4)
        port_col.addWidget(QLabel("Port Server"))
        self._port_spin = QSpinBox()
        self._port_spin.setRange(1, 65535)
        port_col.addWidget(self._port_spin)

        max_col = QVBoxLayout()
        max_col.setSpacing(4)
        max_col.addWidget(QLabel("Batas Upload (MB)"))
        self._max_upload_spin = QSpinBox()
        self._max_upload_spin.setRange(10, 102400)
        self._max_upload_spin.setSingleStep(256)
        max_col.addWidget(self._max_upload_spin)

        port_row.addLayout(port_col)
        port_row.addLayout(max_col)
        grid.addLayout(port_row, 4, 0, 1, 2)

        self._show_hidden_check = QCheckBox("Tampilkan file tersembunyi (awalan titik)")
        grid.addWidget(self._show_hidden_check, 5, 0, 1, 2)

        layout.addLayout(grid)
        layout.addStretch(1)

        actions_row = QHBoxLayout()
        actions_row.addStretch(1)
        self._save_config_btn = QPushButton("Simpan Konfigurasi")
        self._save_config_btn.setProperty("class", "PrimaryBtn")
        self._save_config_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        actions_row.addWidget(self._save_config_btn)
        layout.addLayout(actions_row)

        return card

    def _build_log_card(self) -> QFrame:
        card = QFrame()
        card.setProperty("class", "Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(6)

        header_row = QHBoxLayout()
        title = QLabel("Aktivitas Server (log.json)")
        title.setProperty("class", "SectionTitle")
        header_row.addWidget(title)
        header_row.addStretch(1)

        self._open_log_btn = QPushButton("Lihat Log")
        self._open_log_btn.setProperty("class", "SecondaryBtn")
        self._open_log_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        header_row.addWidget(self._open_log_btn)
        layout.addLayout(header_row)

        self._log_view = QPlainTextEdit()
        self._log_view.setObjectName("LogView")
        self._log_view.setReadOnly(True)
        self._log_view.setMaximumHeight(82)
        layout.addWidget(self._log_view)
        return card

    def _bind_signals(self) -> None:
        self._toggle_server_btn.clicked.connect(self._toggle_server)
        self._browse_share_btn.clicked.connect(lambda: self._pick_directory(self._share_path_input, "Pilih Folder Share"))
        self._browse_upload_btn.clicked.connect(lambda: self._pick_directory(self._upload_path_input, "Pilih Folder Upload"))
        self._save_config_btn.clicked.connect(self._save_configuration)
        self._refresh_ip_btn.clicked.connect(self._refresh_network_endpoints)
        self._endpoint_combo.currentIndexChanged.connect(self._update_qr_from_selection)
        self._port_spin.valueChanged.connect(self._on_port_changed)
        self._copy_url_btn.clicked.connect(self._copy_active_url)
        self._open_browser_btn.clicked.connect(self._open_in_browser)
        self._open_log_btn.clicked.connect(self._open_log_file)

        self._server_runner.started.connect(self._on_server_started)
        self._server_runner.stopped.connect(self._on_server_stopped)
        self._server_runner.error_occurred.connect(self._on_server_error)
        self._server_runner.log_message.connect(self._append_log)

    def _load_config_into_form(self, config: AppConfig) -> None:
        self._share_path_input.setText(str(config.share_path))
        self._upload_path_input.setText(str(config.upload_path))
        self._port_spin.setValue(config.port)
        self._max_upload_spin.setValue(config.max_upload_mb)
        self._show_hidden_check.setChecked(config.show_hidden_files)

    def _build_config_from_form(self) -> AppConfig:
        share_raw = self._share_path_input.text().strip()
        upload_raw = self._upload_path_input.text().strip()
        if not share_raw:
            raise ValueError("Folder Share tidak boleh kosong.")
        if not upload_raw:
            raise ValueError("Folder Upload tidak boleh kosong.")

        return AppConfig(
            app_name=self._config.app_name,
            host=self._config.host,
            port=self._port_spin.value(),
            share_path=Path(share_raw).expanduser().resolve(),
            upload_path=Path(upload_raw).expanduser().resolve(),
            auto_create_dirs=self._config.auto_create_dirs,
            show_hidden_files=self._show_hidden_check.isChecked(),
            max_upload_mb=self._max_upload_spin.value(),
            log_file=self._config.log_file,
            max_log_entries=self._config.max_log_entries,
        )

    def _pick_directory(self, target_input: QLineEdit, title: str) -> None:
        current = target_input.text().strip() or str(Path.home())
        selected = QFileDialog.getExistingDirectory(self, title, current)
        if selected:
            target_input.setText(str(Path(selected).resolve()))

    def _save_configuration(self) -> None:
        try:
            updated = self._build_config_from_form()
            saved_path = updated.save_to_file(self._config_path)
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, "Konfigurasi Tidak Valid", str(exc))
            return

        self._config = updated
        self._append_log(f"Konfigurasi disimpan ke {saved_path}")
        self._refresh_network_endpoints()

        if self._server_runner.is_running:
            self._show_loading_alert("Memulai ulang server dengan konfigurasi baru...")
            self._append_log("Memulai ulang server agar konfigurasi baru aktif...")
            self._server_runner.stop()
            QTimer.singleShot(80, lambda: self._server_runner.start(self._config))
        else:
            QMessageBox.information(self, "Tersimpan", "Konfigurasi berhasil disimpan.")

    def _toggle_server(self) -> None:
        if self._server_runner.is_running:
            self._server_runner.stop()
        else:
            self._start_server()

    def _start_server(self) -> None:
        self._show_loading_alert("Sedang membuka server XeonLive, mohon tunggu...")
        try:
            current_cfg = self._build_config_from_form()
            current_cfg.save_to_file(self._config_path)
            self._config = current_cfg
        except (ValueError, OSError) as exc:
            self._hide_startup_alert()
            self._update_server_status_ui(running=False)
            QMessageBox.warning(self, "Konfigurasi Tidak Valid", str(exc))
            return

        self._refresh_network_endpoints()
        self._server_runner.start(self._config)

    def _on_server_started(self, port: int) -> None:
        self._update_server_status_ui(running=True)
        self._show_ready_alert(f"Server berjalan di port {port} dan siap diakses.")
        self._append_log(f"XeonLive aktif di port {port}.")

    def _on_server_stopped(self) -> None:
        self._hide_startup_alert()
        self._update_server_status_ui(running=False)

    def _on_server_error(self, message: str) -> None:
        self._hide_startup_alert()
        self._update_server_status_ui(running=False)
        QMessageBox.critical(self, "Server Gagal Berjalan", message)

    def _show_loading_alert(self, message: str) -> None:
        self._alert_hide_timer.stop()
        self._startup_alert.setProperty("state", "loading")
        self._startup_alert_text.setProperty("state", "loading")
        self._startup_alert_text.setText(message)
        self._startup_progress.setVisible(True)
        self._startup_alert.setVisible(True)
        self._repolish(self._startup_alert)
        self._repolish(self._startup_alert_text)

        self._status_badge.setText("Memulai...")
        self._status_badge.setProperty("running", "starting")
        self._repolish(self._status_badge)
        self._toggle_server_btn.setEnabled(False)

    def _show_ready_alert(self, message: str) -> None:
        self._startup_alert.setProperty("state", "ready")
        self._startup_alert_text.setProperty("state", "ready")
        self._startup_alert_text.setText(message)
        self._startup_progress.setVisible(False)
        self._startup_alert.setVisible(True)
        self._repolish(self._startup_alert)
        self._repolish(self._startup_alert_text)
        self._alert_hide_timer.start(2500)

    def _hide_startup_alert(self) -> None:
        self._alert_hide_timer.stop()
        self._startup_alert.setVisible(False)

    @staticmethod
    def _repolish(widget: QWidget) -> None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)

    def _update_server_status_ui(self, *, running: bool) -> None:
        flag = "true" if running else "false"
        self._status_badge.setText("Berjalan" if running else "Berhenti")
        self._status_badge.setProperty("running", flag)
        self._repolish(self._status_badge)

        self._toggle_server_btn.setEnabled(True)
        self._toggle_server_btn.setText("Hentikan Server" if running else "Mulai Server")
        self._toggle_server_btn.setProperty("running", flag)
        self._repolish(self._toggle_server_btn)

    def _on_port_changed(self) -> None:
        self._refresh_network_endpoints()

    def _refresh_network_endpoints(self) -> None:
        port = self._port_spin.value()
        previous_ip = None
        if 0 <= self._endpoint_combo.currentIndex() < len(self._endpoints):
            previous_ip = self._endpoints[self._endpoint_combo.currentIndex()].ip

        self._endpoints = self._network_provider.get_endpoints(port)
        self._endpoint_combo.blockSignals(True)
        self._endpoint_combo.clear()

        selected_idx = 0
        for idx, ep in enumerate(self._endpoints):
            self._endpoint_combo.addItem(f"{ep.url} ({ep.label})", ep.url)
            if previous_ip and ep.ip == previous_ip:
                selected_idx = idx

        self._endpoint_combo.setCurrentIndex(selected_idx)
        self._endpoint_combo.blockSignals(False)
        self._update_qr_from_selection()

    def _update_qr_from_selection(self) -> None:
        idx = self._endpoint_combo.currentIndex()
        if idx < 0 or idx >= len(self._endpoints):
            return

        ep = self._endpoints[idx]
        self._active_url_label.setText(ep.url)
        self._virtual_warning.setVisible(ep.is_virtual)
        pixmap = QrCodeRenderer.render_pixmap(ep.url, size_px=200)
        self._qr_label.setPixmap(pixmap)

    def _copy_active_url(self) -> None:
        url = self._active_url_label.text().strip()
        if not url:
            return
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(url)
            self._append_log(f"Alamat disalin ke clipboard: {url}")

    def _open_in_browser(self) -> None:
        url = self._active_url_label.text().strip()
        if not url:
            return
        if not self._server_runner.is_running:
            self._start_server()
        QDesktopServices.openUrl(QUrl(url))

    def _open_log_file(self) -> None:
        if self._log_dialog is None:
            self._log_dialog = LogViewerDialog(self._config.log_file, self)
            self._log_dialog.setStyleSheet(APP_STYLESHEET)
            if self._icon_path is not None:
                self._log_dialog.setWindowIcon(QIcon(str(self._icon_path)))
        else:
            self._log_dialog.reload_logs()
        self._log_dialog.show()
        self._log_dialog.raise_()
        self._log_dialog.activateWindow()

    def _append_log(self, text: str) -> None:
        self._log_view.appendPlainText(text)

    @staticmethod
    def _resolve_app_icon_path() -> Path | None:
        candidates = [
            get_resource_path("xeonlive", "static", "img", "icon.png"),
            get_resource_path("icon", "icon.png"),
            get_resource_path("icon", "icon.ico"),
        ]
        for candidate in candidates:
            if candidate.exists():
                return candidate
        return None

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._server_runner.is_running:
            self._server_runner.stop()
        super().closeEvent(event)
