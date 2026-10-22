"""Panel Qt para convertir y comprimir una imagen sin cambiar su encuadre."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QLabel, QMessageBox,
    QPushButton, QSlider, QVBoxLayout, QWidget,
)

from image_compression import encode_jpeg, save_jpeg
from story_image import load_image


def format_size(size):
    return f"{size / 1_000_000:.2f} MB" if size >= 1_000_000 else f"{size / 1000:.1f} KB"


class CompressionPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.source = None
        self.image = None
        self.encoded = b""
        self.original_size = 0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        heading = QLabel("Convertir y comprimir")
        heading.setStyleSheet("font-size: 24px; font-weight: bold")
        layout.addWidget(heading)
        layout.addWidget(QLabel("JPEG para compartir · Sin recortar ni modificar el original"))
        body = QHBoxLayout()
        body.setSpacing(24)
        layout.addLayout(body)
        self.preview = QLabel("Abrir una imagen\npara comenzar")
        self.preview.setFixedSize(270, 400)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setAccessibleName("Vista previa de la imagen comprimida")
        self.preview.setStyleSheet("background: #ffffff; color: #202020;")
        body.addWidget(self.preview)
        controls = QVBoxLayout()
        body.addLayout(controls)
        self.open_button = QPushButton("Abrir imagen…")
        self.open_button.clicked.connect(self.open_image)
        controls.addWidget(self.open_button)
        self.quality_label = QLabel("Calidad JPEG · 82")
        controls.addWidget(self.quality_label)
        self.quality = QSlider(Qt.Orientation.Horizontal)
        self.quality.setRange(60, 95)
        self.quality.setValue(82)
        self.quality.setTracking(False)
        self.quality.setAccessibleName("Calidad JPEG")
        self.quality.valueChanged.connect(self.update_encoding)
        controls.addWidget(self.quality)
        controls.addWidget(QLabel("Lado más largo · sin ampliar imágenes pequeñas"))
        self.max_side = QComboBox()
        for text, value in (("1600 px · compartir", 1600), ("1920 px · conservar una Story", 1920),
                            ("1280 px · menor peso", 1280), ("Resolución original", None)):
            self.max_side.addItem(text, value)
        self.max_side.currentIndexChanged.connect(self.update_encoding)
        controls.addWidget(self.max_side)
        self.compare = QCheckBox("Ver original para comparar")
        self.compare.toggled.connect(self.update_preview)
        controls.addWidget(self.compare)
        notice = QLabel("JPEG tiene pérdida. Comparar el resultado\nantes de guardar; el peso depende de la imagen.\nLa transparencia se convierte en fondo blanco.")
        controls.addWidget(notice)
        controls.addStretch()
        self.save_button = QPushButton("Guardar JPEG…")
        self.save_button.clicked.connect(self.save_image)
        controls.addWidget(self.save_button)
        self.summary = QLabel("El peso real del JPEG aparecerá al abrir una imagen.")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.status = QLabel("Admite PNG, JPG, WebP, BMP y TIFF.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        for control in (self.quality, self.max_side, self.compare, self.save_button):
            control.setEnabled(False)

    def open_image(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Abrir imagen para comprimir", "",
            "Imágenes (*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff)",
        )
        if not filename:
            return
        try:
            source = Path(filename)
            image = load_image(source)
            original_size = source.stat().st_size
            encoded = encode_jpeg(image, quality=self.quality.value(),
                                  max_side=self.max_side.currentData())
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "No se pudo abrir la imagen", str(error))
            return
        self.source, self.image = source, image
        self.original_size, self.encoded = original_size, encoded
        for control in (self.quality, self.max_side, self.compare, self.save_button):
            control.setEnabled(True)
        self.compare.setChecked(False)
        self.show_result()

    def update_encoding(self):
        self.quality_label.setText(f"Calidad JPEG · {self.quality.value()}")
        if self.image is None:
            return
        try:
            self.encoded = encode_jpeg(self.image, quality=self.quality.value(),
                                       max_side=self.max_side.currentData())
        except (OSError, ValueError) as error:
            self.encoded = b""
            self.save_button.setEnabled(False)
            self.status.setText(f"No se pudo comprimir: {error}")
            return
        self.save_button.setEnabled(True)
        self.show_result()

    def show_result(self):
        size = len(self.encoded)
        reduction = (1 - size / self.original_size) * 100
        change = f"Reducción: {reduction:.1f} %" if reduction > 0 else "Sin reducción: el JPEG no pesa menos."
        self.summary.setText(f"Antes: {format_size(self.original_size)} · Después: {format_size(size)}\n{change}")
        self.status.setText(f"{self.source.name} · Vista previa del JPEG; cambiar de pestaña no altera la Story.")
        self.update_preview()

    def update_preview(self):
        if self.image is None or not self.encoded:
            return
        if self.compare.isChecked():
            original = self.image.copy()
            original.thumbnail((270, 400))
            data = original.tobytes()
            qt_image = QImage(data, original.width, original.height, original.width * 4,
                              QImage.Format.Format_RGBA8888).copy()
            pixmap = QPixmap.fromImage(qt_image)
        else:
            pixmap = QPixmap()
            pixmap.loadFromData(self.encoded, "JPEG")
        self.preview.setPixmap(pixmap.scaled(
            self.preview.size(), Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation))
        label = "original" if self.compare.isChecked() else "JPEG comprimido"
        self.preview.setAccessibleName(f"Vista previa: {label}")

    def save_image(self):
        if self.source is None or not self.encoded:
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, "Guardar copia JPEG",
            str(self.source.with_name(self.source.stem + "_ligera.jpg")), "JPEG (*.jpg *.jpeg)",
        )
        if not filename:
            return
        output = Path(filename)
        if not output.suffix:
            output = output.with_suffix(".jpg")
        try:
            save_jpeg(self.encoded, output)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "No se pudo guardar el JPEG",
                                f"{error}\n\nElegir un nombre nuevo; no se reemplazan archivos existentes.")
            return
        self.status.setText(f"Copia guardada: {output.name} · {format_size(len(self.encoded))}")
