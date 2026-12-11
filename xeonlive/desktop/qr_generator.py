from __future__ import annotations

import qrcode
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap


class QrCodeRenderer:
    """Generates crisp QPixmap QR codes for LAN server URLs."""

    @staticmethod
    def render_pixmap(
        data: str,
        *,
        size_px: int = 220,
        foreground: str = "#0F1F33",
        background: str = "#FFFFFF",
    ) -> QPixmap:
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=1,
            border=2,
        )
        qr.add_data(data)
        qr.make(fit=True)
        matrix = qr.get_matrix()

        modules = len(matrix)
        if modules == 0:
            return QPixmap(size_px, size_px)

        image = QImage(size_px, size_px, QImage.Format.Format_ARGB32)
        image.fill(QColor(background))

        cell_size = size_px / modules
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        fg_color = QColor(foreground)

        for row_idx, row in enumerate(matrix):
            for col_idx, is_dark in enumerate(row):
                if not is_dark:
                    continue
                x = int(round(col_idx * cell_size))
                y = int(round(row_idx * cell_size))
                w = int(round((col_idx + 1) * cell_size)) - x
                h = int(round((row_idx + 1) * cell_size)) - y
                painter.fillRect(x, y, max(w, 1), max(h, 1), fg_color)

        painter.end()
        pixmap = QPixmap.fromImage(image)
        return pixmap.scaled(
            size_px,
            size_px,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation,
        )
