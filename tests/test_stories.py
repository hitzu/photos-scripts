import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from story_image import export_story, load_image, render_story
from stories import StoryWindow


class StoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.source = Path(self.directory.name) / "original.png"
        image = Image.new("RGB", (600, 300), "red")
        image.paste("blue", (300, 0, 600, 300))
        image.save(self.source)
        self.original = self.source.read_bytes()

    def test_fit_preserves_entire_image_without_stretching(self):
        result = render_story(load_image(self.source), size=(180, 320))
        self.assertEqual(result.size, (180, 320))
        self.assertEqual(result.getpixel((10, 160)), (255, 0, 0))
        self.assertEqual(result.getpixel((170, 160)), (0, 0, 255))
        self.assertNotEqual(result.getpixel((85, 10)), result.getpixel((85, 160)))

    def test_fill_can_reframe_and_zoom(self):
        image = load_image(self.source)
        left = render_story(image, mode="fill", offset=(-1, 0), size=(180, 320))
        right = render_story(image, mode="fill", offset=(1, 0), size=(180, 320))
        self.assertEqual(left.getpixel((90, 160)), (255, 0, 0))
        self.assertEqual(right.getpixel((90, 160)), (0, 0, 255))
        zoomed = render_story(image, mode="fill", zoom=2, offset=(1, 0))
        self.assertEqual(zoomed.size, (1080, 1920))
        self.assertEqual(zoomed.getpixel((540, 960)), (0, 0, 255))

    def test_exif_orientation_is_applied(self):
        path = self.source.with_suffix(".jpg")
        image = Image.new("RGB", (80, 40), "red")
        exif = Image.Exif()
        exif[274] = 6
        image.save(path, exif=exif)
        self.assertEqual(load_image(path).size, (40, 80))

    def test_transparency_has_a_solid_background(self):
        image = Image.new("RGBA", (40, 40), (255, 0, 0, 0))
        result = render_story(image, size=(90, 160))
        self.assertEqual(result.mode, "RGB")
        self.assertEqual(result.getpixel((45, 80)), (32, 32, 32))

    def test_export_png_and_jpeg_preserves_source(self):
        for extension in (".png", ".jpg"):
            output = self.source.with_name("story" + extension)
            export_story(load_image(self.source), output)
            with Image.open(output) as result:
                self.assertEqual(result.size, (1080, 1920))
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_export_refuses_existing_files_and_unsupported_formats(self):
        with self.assertRaises(FileExistsError):
            export_story(load_image(self.source), self.source)
        output = self.source.with_suffix(".gif")
        with self.assertRaises(ValueError):
            export_story(load_image(self.source), output)
        self.assertFalse(output.exists())
        self.assertEqual(self.source.read_bytes(), self.original)

    def open_window(self):
        window = StoryWindow()
        self.addCleanup(window.close)
        window.show()
        self.app.processEvents()
        with patch("stories.QFileDialog.getOpenFileName", return_value=(str(self.source), "")):
            QTest.mouseClick(window.open_button, Qt.MouseButton.LeftButton)
        self.app.processEvents()
        return window

    def test_gui_open_adjust_reset_and_save(self):
        window = self.open_window()
        self.assertTrue(window.save_button.isEnabled())
        window.mode.setCurrentIndex(1)
        window.zoom.setValue(150)
        start = window.preview.rect().center()
        QTest.mousePress(window.preview, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(window.preview, start + QPoint(40, 20))
        QTest.mouseRelease(window.preview, Qt.MouseButton.LeftButton, pos=start + QPoint(40, 20))
        self.assertNotEqual(window.preview.offset, (0.0, 0.0))
        output = self.source.with_name("from_gui.png")
        with patch("stories.QFileDialog.getSaveFileName", return_value=(str(output), "")):
            QTest.mouseClick(window.save_button, Qt.MouseButton.LeftButton)
        expected = render_story(load_image(self.source), mode="fill", zoom=1.5,
                                offset=window.preview.offset)
        with Image.open(output) as actual:
            self.assertEqual(actual.tobytes(), expected.tobytes())
        QTest.mouseClick(window.reset_button, Qt.MouseButton.LeftButton)
        self.assertEqual(window.zoom.value(), 100)
        self.assertEqual(window.preview.offset, (0.0, 0.0))
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_gui_invalid_image_keeps_previous_image(self):
        window = self.open_window()
        with patch("stories.QFileDialog.getOpenFileName", return_value=(str(self.source.with_suffix('.bad')), "")), \
             patch("stories.QMessageBox.warning") as warning:
            QTest.mouseClick(window.open_button, Qt.MouseButton.LeftButton)
        warning.assert_called_once()
        self.assertTrue(window.save_button.isEnabled())
        self.assertEqual(window.source, self.source)

    def test_gui_export_error_is_reported_without_overwriting(self):
        window = self.open_window()
        with patch("stories.QFileDialog.getSaveFileName", return_value=(str(self.source), "")), \
             patch("stories.QMessageBox.warning") as warning:
            QTest.mouseClick(window.save_button, Qt.MouseButton.LeftButton)
        warning.assert_called_once()
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_empty_window_and_cancel_are_safe(self):
        window = StoryWindow()
        self.addCleanup(window.close)
        self.assertFalse(window.save_button.isEnabled())
        with patch("stories.QFileDialog.getOpenFileName", return_value=("", "")):
            window.open_image()
        self.assertIsNone(window.source)


if __name__ == "__main__":
    unittest.main()
