from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from xeonlive.models import ActivityLogger


EVENT_LABELS = {
    "all": "Semua Aktivitas",
    "upload": "Upload",
    "download": "Download",
    "preview": "Pratinjau",
    "access": "Akses Halaman",
    "browse": "Buka Folder",
    "upload_conflict": "Konflik Upload",
    "blocked": "Akses Diblokir",
}

EVENT_COLORS = {
    "upload": ("#E7F6EC", "#14532D"),
    "download": ("#EAF2FB", "#00529C"),
    "preview": ("#EEF4FA", "#24476B"),
    "access": ("#F1F5F9", "#334155"),
    "browse": ("#F1F5F9", "#334155"),
    "upload_conflict": ("#FFF6E5", "#8A4B08"),
    "blocked": ("#FDECEC", "#991B1B"),
}


class LogViewerDialog(QDialog):
    """In-app PySide6 dialog to inspect, filter, search, and clear log.json."""

    def __init__(self, log_file: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._logger = ActivityLogger(log_file)
        self._entries: list[dict[str, object]] = []

        self.setWindowTitle("Riwayat Aktivitas Server - XeonLive")
        self.setMinimumSize(820, 540)
        self.resize(920, 580)

        self._build_ui()
        self._bind_signals()
        self.reload_logs()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Matching Blue Light header bar
        header = QFrame()
        header.setObjectName("HeaderBar")
        header_row = QHBoxLayout(header)
        header_row.setContentsMargins(20, 14, 20, 14)
        header_row.setSpacing(12)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel("Riwayat Aktivitas Server")
        title.setObjectName("BrandTitle")
        self._summary_label = QLabel("Memuat riwayat...")
        self._summary_label.setObjectName("BrandSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(self._summary_label)
        header_row.addLayout(title_col)
        header_row.addStretch(1)

        self._refresh_btn = QPushButton("Segarkan")
        self._refresh_btn.setProperty("class", "HeaderOutlineBtn")
        self._refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        header_row.addWidget(self._refresh_btn)

        self._clear_btn = QPushButton("Bersihkan Log")
        self._clear_btn.setProperty("class", "HeaderOutlineBtn")
        self._clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        header_row.addWidget(self._clear_btn)
        outer.addWidget(header)

        # Main body
        body = QWidget(self)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(20, 16, 20, 18)
        layout.setSpacing(12)

        # Filter bar
        filter_row = QHBoxLayout()
        filter_row.setSpacing(10)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Cari IP klien, nama file, atau keterangan...")
        filter_row.addWidget(self._search_input, stretch=1)

        self._event_combo = QComboBox()
        self._event_combo.setMinimumWidth(185)
        for key, label in EVENT_LABELS.items():
            self._event_combo.addItem(label, key)
        filter_row.addWidget(self._event_combo)
        layout.addLayout(filter_row)

        # Table / Empty State card
        table_card = QFrame()
        table_card.setProperty("class", "Card")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(2, 2, 2, 2)

        self._content_stack = QStackedWidget()

        # Page 0: Empty state
        empty_page = QWidget()
        empty_layout = QVBoxLayout(empty_page)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.setSpacing(6)
        self._empty_title = QLabel("Belum ada aktivitas yang tercatat")
        self._empty_title.setProperty("class", "SectionTitle")
        self._empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_desc = QLabel(
            "Riwayat akses halaman, unduhan, dan unggahan dari perangkat lain akan tampil di sini."
        )
        self._empty_desc.setProperty("class", "HintLabel")
        self._empty_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_desc.setWordWrap(True)
        empty_layout.addWidget(self._empty_title)
        empty_layout.addWidget(self._empty_desc)
        self._content_stack.addWidget(empty_page)

        # Page 1: Table
        self._table = QTableWidget(0, 5)
        self._table.setHorizontalHeaderLabels(["Waktu", "Aktivitas", "IP Klien", "File", "Keterangan"])
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.verticalHeader().setDefaultSectionSize(34)
        self._table.setShowGrid(False)
        self._table.setWordWrap(False)

        tbl_header = self._table.horizontalHeader()
        tbl_header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        tbl_header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        tbl_header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        tbl_header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        tbl_header.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        tbl_header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self._table.setColumnWidth(3, 180)
        self._content_stack.addWidget(self._table)

        table_layout.addWidget(self._content_stack)
        layout.addWidget(table_card, stretch=1)

        # Footer
        footer_row = QHBoxLayout()
        self._open_raw_btn = QPushButton("Buka File log.json")
        self._open_raw_btn.setProperty("class", "SecondaryBtn")
        self._open_raw_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        footer_row.addWidget(self._open_raw_btn)
        footer_row.addStretch(1)

        self._close_btn = QPushButton("Tutup")
        self._close_btn.setProperty("class", "PrimaryBtn")
        self._close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        footer_row.addWidget(self._close_btn)
        layout.addLayout(footer_row)

        outer.addWidget(body, stretch=1)

    def _bind_signals(self) -> None:
        self._refresh_btn.clicked.connect(self.reload_logs)
        self._clear_btn.clicked.connect(self._confirm_clear_logs)
        self._search_input.textChanged.connect(self._apply_filters)
        self._event_combo.currentIndexChanged.connect(self._apply_filters)
        self._open_raw_btn.clicked.connect(self._open_raw_file)
        self._close_btn.clicked.connect(self.close)

    def reload_logs(self) -> None:
        self._entries = list(reversed(self._logger.read_all()))
        self._apply_filters()

    def _apply_filters(self) -> None:
        selected_event = str(self._event_combo.currentData() or "all")
        keyword = self._search_input.text().strip().lower()

        filtered: list[dict[str, object]] = []
        for entry in self._entries:
            event_type = str(entry.get("event", ""))
            if selected_event != "all" and event_type != selected_event:
                continue

            if keyword:
                haystack = " ".join(
                    [
                        str(entry.get("timestamp", "")),
                        event_type,
                        str(entry.get("client_ip", "")),
                        str(entry.get("filename", "")),
                        str(entry.get("detail", "")),
                    ]
                ).lower()
                if keyword not in haystack:
                    continue

            filtered.append(entry)

        self._populate_table(filtered)
        unique_ips = len({str(e.get("client_ip", "")) for e in self._entries if e.get("client_ip")})
        self._summary_label.setText(
            f"Menampilkan {len(filtered)} dari {len(self._entries)} aktivitas | {unique_ips} IP unik"
        )

        if not filtered:
            if self._entries:
                self._empty_title.setText("Tidak ada aktivitas yang cocok")
                self._empty_desc.setText("Ubah kata kunci pencarian atau pilih filter 'Semua Aktivitas'.")
            else:
                self._empty_title.setText("Belum ada aktivitas yang tercatat")
                self._empty_desc.setText(
                    "Riwayat akses halaman, unduhan, dan unggahan dari perangkat lain akan tampil di sini."
                )
            self._content_stack.setCurrentIndex(0)
        else:
            self._content_stack.setCurrentIndex(1)

    def _populate_table(self, entries: list[dict[str, object]]) -> None:
        self._table.setRowCount(len(entries))
        for row_idx, entry in enumerate(entries):
            timestamp = str(entry.get("timestamp", "")).replace("T", " ")
            event_key = str(entry.get("event", ""))
            event_label = EVENT_LABELS.get(event_key, event_key.upper())
            client_ip = str(entry.get("client_ip", ""))
            filename = str(entry.get("filename", "")) or "-"
            detail = str(entry.get("detail", ""))

            time_item = QTableWidgetItem(timestamp)
            event_item = QTableWidgetItem(event_label)
            ip_item = QTableWidgetItem(client_ip)
            file_item = QTableWidgetItem(filename)
            detail_item = QTableWidgetItem(detail)

            bg_hex, fg_hex = EVENT_COLORS.get(event_key, ("#F1F5F9", "#0F1F33"))
            event_item.setBackground(QColor(bg_hex))
            event_item.setForeground(QColor(fg_hex))

            self._table.setItem(row_idx, 0, time_item)
            self._table.setItem(row_idx, 1, event_item)
            self._table.setItem(row_idx, 2, ip_item)
            self._table.setItem(row_idx, 3, file_item)
            self._table.setItem(row_idx, 4, detail_item)

    def _confirm_clear_logs(self) -> None:
        answer = QMessageBox.question(
            self,
            "Bersihkan Riwayat Log",
            "Hapus seluruh isi log.json? Tindakan ini tidak dapat dibatalkan.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._logger.clear()
            self.reload_logs()

    def _open_raw_file(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._logger.log_file)))
