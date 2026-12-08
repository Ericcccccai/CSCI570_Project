"""Regression checks for invalid metrics being accepted as passing output."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("run_tests", ROOT / "run_tests.py")
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


class OutputValidationTests(unittest.TestCase):
    def problems(self, time_ms="0.001", memory="3300", suffix=""):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "output.txt"
            output.write_text(f"0\nA\nA\n{time_ms}\n{memory}\n{suffix}", encoding="utf-8")
            return runner.check_output("A", "A", output)[3]

    def test_accepts_finite_nonnegative_time_and_positive_memory(self):
        self.assertEqual([], self.problems(time_ms="0"))

    def test_rejects_nonfinite_and_negative_time(self):
        for value in ("nan", "inf", "-inf", "-1"):
            with self.subTest(value=value):
                self.assertTrue(self.problems(time_ms=value))

    def test_rejects_unavailable_or_nonfinite_memory(self):
        for value in ("nan", "inf", "-inf", "-1", "0"):
            with self.subTest(value=value):
                self.assertTrue(self.problems(memory=value))

    def test_rejects_extra_blank_output_lines(self):
        self.assertTrue(self.problems(suffix="\n"))


if __name__ == "__main__":
    unittest.main()
