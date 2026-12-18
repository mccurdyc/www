#!/usr/bin/env python3
"""Unit tests for photo-post.py."""

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

# Load photo-post.py as a module despite the hyphen in its filename.
_spec = importlib.util.spec_from_file_location(
    "photo_post",
    str(Path(__file__).parent / "photo-post.py"),
)
photo_post = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(photo_post)


class TestListImages(unittest.TestCase):
    """Tests for list_images."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.photos_root = Path(self.temp_dir.name)
        self.image_dir = self.photos_root / "2026/early"
        self.image_dir.mkdir(parents=True)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_filters_non_images_and_returns_site_paths(self):
        """Only local image files are emitted as site-relative paths."""
        (self.image_dir / "1.jpeg").touch()
        (self.image_dir / "2.JPG").touch()
        (self.image_dir / "notes.txt").touch()
        (self.image_dir / "nested").mkdir()

        with patch.object(photo_post, "PHOTOS_ROOT", self.photos_root):
            images = photo_post.list_images("2026/early")

        self.assertEqual(
            images,
            ["/images/2026/early/1.jpeg", "/images/2026/early/2.JPG"],
        )

    def test_natural_sort_order(self):
        """Filenames sort numerically (1, 2, 10) instead of lexicographically."""
        for name in ["10.jpeg", "1.jpeg", "2.jpeg", "11.jpeg"]:
            (self.image_dir / name).touch()

        with patch.object(photo_post, "PHOTOS_ROOT", self.photos_root):
            images = photo_post.list_images("2026/early")

        self.assertEqual(
            [Path(path).name for path in images],
            ["1.jpeg", "2.jpeg", "10.jpeg", "11.jpeg"],
        )


if __name__ == "__main__":
    unittest.main()
