"""Run with python3 -m unittest discover -s tests."""
import tempfile
import unittest
from pathlib import Path

from tools.slop_check import check_text


class GameCopy(unittest.TestCase):
    def test_source_literals(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "Story.cpp"
            path.write_text('/* "as you can see"\n */ // "in order to"\n'
                            'auto x = TEXT("Hold to heat");\n')
            self.assertEqual(check_text([folder]), [])
            with path.open("a") as output:
                output.write('auto y = TEXT("As you can see, hold to heat.");\n')
            self.assertEqual(check_text([folder]),
                             [f"{path}:4 check filler 'As you can see'"])

    def test_rules_and_includes(self):
        with tempfile.TemporaryDirectory() as folder:
            for suffix in (".inl", ".h"):
                path = Path(folder) / ("Jobs" + suffix)
                path.write_text('{"in order to build", "in order to mine"};')
                self.assertEqual(len(check_text([path])), 2)
