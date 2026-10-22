import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import io
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageChops, ImageFilter, ImageStat
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from image_compression import encode_jpeg, save_jpeg
from stories import StoryWindow


class CompressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        pixels = random.Random(42).randbytes(1800 * 1200 * 3)
        cls.photo = Image.frombytes("RGB", (1800, 1200), pixels).filter(
            ImageFilter.GaussianBlur(1.5))
        buffer = io.BytesIO()
        cls.photo.save(buffer, "PNG")
        cls.original_bytes = buffer.getvalue()

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.source = Path(self.directory.name) / "photo.png"
        self.source.write_bytes(self.original_bytes)

    def test_png_to_progressive_jpeg_reduces_size_with_bounded_fixture_error(self):
        encoded = encode_jpeg(self.photo, max_side=None)
        with Image.open(io.BytesIO(encoded)) as result:
            self.assertEqual(result.format, "JPEG")
            self.assertEqual(result.size, self.photo.size)
            self.assertTrue(result.info.get("progressive"))
            error = ImageStat.Stat(ImageChops.difference(self.photo, result)).mean
            self.assertLess(max(error), 8)
        self.assertLess(len(encoded), len(self.original_bytes) // 3)
        self.assertEqual(self.source.read_bytes(), self.original_bytes)

    def test_resize_keeps_aspect_ratio_without_story_crop_or_upscaling(self):
        with Image.open(io.BytesIO(encode_jpeg(self.photo, max_side=1200))) as result:
            self.assertEqual(result.size, (1200, 800))
        small = Image.new("RGB", (120, 80), "red")
        with Image.open(io.BytesIO(encode_jpeg(small))) as result:
            self.assertEqual(result.size, small.size)

    def test_quality_is_adjustable_and_transparency_is_white(self):
        self.assertLess(len(encode_jpeg(self.photo, quality=60)),
                        len(encode_jpeg(self.photo, quality=95)))
        transparent = Image.new("RGBA", (20, 20), (255, 0, 0, 0))
        with Image.open(io.BytesIO(encode_jpeg(transparent))) as result:
            self.assertEqual(result.getpixel((10, 10)), (255, 255, 255))

    def test_save_exact_encoded_bytes_and_reject_existing_file(self):
        data = encode_jpeg(self.photo)
        output = self.source.with_suffix(".jpg")
        save_jpeg(data, output)
        self.assertEqual(output.read_bytes(), data)
        with self.assertRaises(FileExistsError):
            save_jpeg(data, output)
        self.assertEqual(output.read_bytes(), data)
        with self.assertRaises(ValueError):
            save_jpeg(data, self.source)
        self.assertEqual(self.source.read_bytes(), self.original_bytes)

    def open_panel(self):
        window = StoryWindow()
        self.addCleanup(window.close)
        window.tabs.setCurrentIndex(1)
        window.show()
        self.app.processEvents()
        panel = window.compression
        with patch("compression_panel.QFileDialog.getOpenFileName", return_value=(str(self.source), "")):
            QTest.mouseClick(panel.open_button, Qt.MouseButton.LeftButton)
        return window, panel

    def test_gui_preview_size_quality_and_save_match_actual_jpeg(self):
        window, panel = self.open_panel()
        self.assertEqual(window.tabs.tabText(0), "Stories")
        self.assertTrue(panel.save_button.isEnabled())
        self.assertIn("Antes:", panel.summary.text())
        self.assertIn("Después:", panel.summary.text())
        self.assertFalse(panel.preview.pixmap().isNull())
        first = panel.encoded
        compressed_preview = panel.preview.pixmap().toImage()
        panel.compare.setChecked(True)
        self.assertIn("original", panel.preview.accessibleName())
        self.assertEqual(panel.encoded, first)
        panel.compare.setChecked(False)
        self.assertEqual(panel.preview.pixmap().toImage(), compressed_preview)
        panel.quality.setValue(70)
        panel.max_side.setCurrentIndex(panel.max_side.findData(1280))
        self.assertNotEqual(first, panel.encoded)
        with Image.open(io.BytesIO(panel.encoded)) as image:
            self.assertEqual(image.size, (1280, 853))
        expected = panel.encoded
        output = self.source.with_name("compressed.jpg")
        with patch("compression_panel.QFileDialog.getSaveFileName", return_value=(str(output), "")):
            QTest.mouseClick(panel.save_button, Qt.MouseButton.LeftButton)
        self.assertEqual(output.read_bytes(), expected)
        self.assertIn("Copia guardada", panel.status.text())
        self.assertEqual(self.source.read_bytes(), self.original_bytes)
        self.assertFalse(window.save_button.isEnabled())

    def test_gui_cancel_invalid_input_and_overwrite_preserve_state(self):
        _, panel = self.open_panel()
        previous = panel.encoded
        for filename in ("", str(self.source.with_suffix(".missing"))):
            with patch("compression_panel.QFileDialog.getOpenFileName", return_value=(filename, "")), \
                 patch("compression_panel.QMessageBox.warning") as warning:
                QTest.mouseClick(panel.open_button, Qt.MouseButton.LeftButton)
                self.assertEqual(warning.call_count, bool(filename))
            self.assertEqual(panel.encoded, previous)
        with patch("compression_panel.QFileDialog.getSaveFileName", return_value=("", "")):
            QTest.mouseClick(panel.save_button, Qt.MouseButton.LeftButton)
        self.assertEqual(set(Path(self.directory.name).iterdir()), {self.source})
        output = self.source.with_suffix(".jpg")
        output.write_bytes(b"existing")
        with patch("compression_panel.QFileDialog.getSaveFileName", return_value=(str(output), "")), \
             patch("compression_panel.QMessageBox.warning") as warning:
            QTest.mouseClick(panel.save_button, Qt.MouseButton.LeftButton)
        warning.assert_called_once()
        self.assertEqual(output.read_bytes(), b"existing")
        self.assertEqual(self.source.read_bytes(), self.original_bytes)

    def test_gui_reports_when_output_is_larger(self):
        Image.new("RGB", (20, 20), "white").save(self.source, "PNG")
        _, panel = self.open_panel()
        self.assertIn("Sin reducción", panel.summary.text())
        self.assertTrue(panel.save_button.isEnabled())

    def test_tabs_preserve_story_state(self):
        window, panel = self.open_panel()
        window.tabs.setCurrentIndex(0)
        with patch("stories.QFileDialog.getOpenFileName", return_value=(str(self.source), "")):
            QTest.mouseClick(window.open_button, Qt.MouseButton.LeftButton)
        window.mode.setCurrentIndex(1)
        window.zoom.setValue(140)
        window.tabs.setCurrentIndex(1)
        panel.quality.setValue(75)
        self.assertEqual(window.source, self.source)
        self.assertEqual(window.preview.mode, "fill")
        self.assertEqual(window.preview.zoom, 1.4)
        self.assertTrue(window.save_button.isEnabled())

    def test_gui_empty_state_is_disabled(self):
        window = StoryWindow()
        self.addCleanup(window.close)
        self.assertFalse(window.compression.save_button.isEnabled())
        self.assertFalse(window.compression.quality.isEnabled())


if __name__ == "__main__":
    unittest.main()
