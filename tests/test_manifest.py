import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.manifest import generate
from tools.slop_check import check_content


class AssetReview(unittest.TestCase):
    def test_review_tracks_content_and_attribution(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            content = root / "Content"
            manifest = root / "manifest.csv"
            asset = content / "Film/SM_Flyer.uasset"
            asset.parent.mkdir(parents=True)
            asset.write_bytes(b"pilot")
            generate(content, manifest)
            self.assertTrue(check_content(content, True, manifest))
            with manifest.open() as source:
                row = next(csv.DictReader(source))
            self.assertIn("Epic", row["licence"])
            row["status"] = "final"
            with manifest.open("w", newline="") as output:
                writer = csv.DictWriter(output, row.keys())
                writer.writeheader()
                writer.writerow(row)
            generate(content, manifest)
            self.assertEqual(check_content(content, True, manifest), [])
            asset.write_bytes(b"changed")
            self.assertTrue(check_content(content, True, manifest))
            generate(content, manifest)
            self.assertIn("draft", manifest.read_text())
            asset.unlink()
            generate(content, manifest)
            self.assertTrue(check_content(content, True, manifest))

    def test_empty_release_is_rejected(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertTrue(check_content(root / "absent", True))
            self.assertFalse(check_content(root / "absent", False))
