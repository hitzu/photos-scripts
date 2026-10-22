#!/usr/bin/env python3
"""Editor local de Stories y compresión. Ejecutar: python stories.py"""
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QPushButton, QSlider, QTabWidget, QVBoxLayout, QWidget,
)

from story_image import export_story, load_image, render_story
from compression_panel import CompressionPanel


class StoryPreview(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(270, 480)
        self.setAccessibleName("Vista previa de la Story")
        self.setToolTip("Arrastrar la imagen para ajustar su posición")
        self.image = None
        self.mode = "fit"
        self.zoom = 1.0
        self.offset = (0.0, 0.0)
        self.anchor = None
        self.pixmap = None

    def refresh(self):
        if self.image is not None:
            image = render_story(self.image, mode=self.mode, zoom=self.zoom,
                                 offset=self.offset, size=(self.width(), self.height()))
            data = image.tobytes()
            qt_image = QImage(data, image.width, image.height, image.width * 3,
                              QImage.Format.Format_RGB888).copy()
            self.pixmap = QPixmap.fromImage(qt_image)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        if self.pixmap is not None:
            painter.drawPixmap(0, 0, self.pixmap)
        else:
            painter.fillRect(self.rect(), Qt.GlobalColor.black)
            painter.setPen(Qt.GlobalColor.white)
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Abrir una imagen\npara comenzar\n\n9:16")

    def mousePressEvent(self, event):
        if self.image is not None and event.button() == Qt.MouseButton.LeftButton:
            self.anchor = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if self.anchor is None:
            return
        delta = event.position() - self.anchor
        self.anchor = event.position()
        scale_fn = min if self.mode == "fit" else max
        scale = scale_fn(self.width() / self.image.width,
                         self.height() / self.image.height) * self.zoom
        gaps = (self.width() - self.image.width * scale,
                self.height() - self.image.height * scale)
        self.offset = tuple(
            max(-1.0, min(1.0, previous + 2 * movement / gap)) if abs(gap) > 1 else 0.0
            for previous, movement, gap in zip(self.offset, (delta.x(), delta.y()), gaps)
        )
        self.refresh()

    def mouseReleaseEvent(self, event):
        self.anchor = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)


class StoryWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.source = None
        self.setWindowTitle("Fotos · Stories y compresión")
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        root = QWidget()
        self.tabs.addTab(root, "Stories")
        self.compression = CompressionPanel()
        self.tabs.addTab(self.compression, "Convertir y comprimir")
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 24, 24, 24)
        heading = QLabel("Preparar una Story")
        heading.setStyleSheet("font-size: 24px; font-weight: bold")
        layout.addWidget(heading)
        layout.addWidget(QLabel("Formato vertical · 1080 × 1920 px · Sin modificar el original"))
        body = QHBoxLayout()
        body.setSpacing(24)
        layout.addLayout(body)
        self.preview = StoryPreview()
        body.addWidget(self.preview)
        controls = QVBoxLayout()
        body.addLayout(controls)
        self.open_button = QPushButton("Abrir imagen…")
        self.open_button.clicked.connect(self.open_image)
        controls.addWidget(self.open_button)
        controls.addWidget(QLabel("Encuadre"))
        self.mode = QComboBox()
        self.mode.addItems(["Conservar todo · fondo difuminado", "Llenar · recortar bordes"])
        self.mode.currentIndexChanged.connect(self.reset_view)
        controls.addWidget(self.mode)
        self.zoom_label = QLabel("Zoom · 100 %")
        controls.addWidget(self.zoom_label)
        self.zoom = QSlider(Qt.Orientation.Horizontal)
        self.zoom.setRange(100, 300)
        self.zoom.setAccessibleName("Zoom de la imagen")
        self.zoom.setValue(100)
        self.zoom.valueChanged.connect(self.update_view)
        controls.addWidget(self.zoom)
        hint = QLabel("Arrastrar la imagen para ajustar\nel encuadre. Usar el zoom para ampliar.")
        controls.addWidget(hint)
        self.reset_button = QPushButton("Restablecer encuadre")
        self.reset_button.clicked.connect(self.reset_view)
        controls.addWidget(self.reset_button)
        controls.addStretch()
        self.save_button = QPushButton("Guardar copia…")
        self.save_button.clicked.connect(self.save_image)
        controls.addWidget(self.save_button)
        self.status = QLabel("Elegir una imagen JPG, PNG, WebP, BMP o TIFF.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        for control in (self.mode, self.zoom, self.reset_button, self.save_button):
            control.setEnabled(False)
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #181c25; color: #edf0f7; }
            QPushButton, QComboBox { background: #30394b; padding: 10px;
                                    border-radius: 6px; }
            QPushButton:hover { background: #465572; }
            QPushButton:disabled, QComboBox:disabled { color: #7d8491; }
            QSlider { min-height: 28px; }
        """)
        self.adjustSize()

    def open_image(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Abrir imagen", "", "Imágenes (*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff)"
        )
        if not filename:
            return
        try:
            image = load_image(Path(filename))
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "No se pudo abrir la imagen", str(error))
            return
        self.source = Path(filename)
        self.preview.image = image
        for control in (self.mode, self.zoom, self.reset_button, self.save_button):
            control.setEnabled(True)
        self.mode.setCurrentIndex(0)
        self.reset_view()
        self.status.setText(f"{self.source.name} · {image.width} × {image.height} px")

    def update_view(self):
        self.preview.mode = "fit" if self.mode.currentIndex() == 0 else "fill"
        self.preview.zoom = self.zoom.value() / 100
        self.zoom_label.setText(f"Zoom · {self.zoom.value()} %")
        self.preview.refresh()

    def reset_view(self):
        self.preview.offset = (0.0, 0.0)
        self.zoom.setValue(100)
        self.update_view()

    def save_image(self):
        if self.source is None:
            return
        filename, selected = QFileDialog.getSaveFileName(
            self, "Guardar copia de la Story", str(self.source.with_name(self.source.stem + "_story.png")),
            "PNG (*.png);;JPEG (*.jpg *.jpeg)",
        )
        if not filename:
            return
        output = Path(filename)
        if not output.suffix:
            output = output.with_suffix(".jpg" if selected.startswith("JPEG") else ".png")
        try:
            export_story(self.preview.image, output, mode=self.preview.mode,
                         zoom=self.preview.zoom, offset=self.preview.offset)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "No se pudo guardar la copia",
                                f"{error}\n\nElegir un nombre nuevo; no se reemplazan archivos existentes.")
            return
        self.status.setText(f"Copia guardada: {output.name} · 1080 × 1920 px")


def main():
    app = QApplication(sys.argv)
    window = StoryWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
