import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.campaign_stalls import report


class StallReportTest(unittest.TestCase):
    def test_packaged_pilot_without_editor_trace(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "play.txt"
            path.write_text(
                "OREPLAY 23 s  wall film 1600 frames, p99 17.0 ms, worst 62.0 ms, 1 over 50 ms\n"
                "OREPLAY 23 s  done, 0 failed, 0 pictures\n"
            )
            output = io.StringIO()
            with redirect_stdout(output):
                report(path)
            self.assertIn("film 1600 frames", output.getvalue())
            self.assertIn("done, 0 failed", output.getvalue())

    def test_fast_landing_and_slow_reveal_are_separate(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "pilot.log"
            path.write_text(
                "OREPLAY 400 s  beat -1 job 11\n"
                "OREDOCK rules 1.1 rocks 0.2 cleanup 0.1 save 1.1 ms\n"
                "OREPAUSE 155 ms: frame 2363, game 1 render 170 gpu 12, "
                "worn 0->0, face -1, mode 0 tab 0 try -1 veil 0.0 film 1, loaded\n"
            )
            output = io.StringIO()
            with redirect_stdout(output):
                report(path)
            text = output.getvalue()
            self.assertIn("Landing at job 11, 2.5 ms", text)
            self.assertRegex(text, r"film\s+1 over 50 ms")
            self.assertNotRegex(text, r"dock\s+1 over")
            self.assertIn("No pilot completion", text)
