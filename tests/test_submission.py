"""Regression checks for the local submission packager; no real student IDs."""

from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
IDS = ["1000000001", "1000000002", "1000000003", "1000000004"]
TEAM = "_".join(IDS)


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="csci570-package-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        shutil.copyfile(ROOT / "make_submission.py", self.repo / "make_submission.py")
        self.shell = b'#!/bin/bash\r\nprintf "test\\n"\r\n'
        self.source = b"// C++ fixture\r\nint main() { return 0; }\r\n"
        self.pdf = b"%PDF-1.4\r\n% binary bytes must be preserved: \x00\xff\r\n%%EOF\r\n"
        for name in ("basic", "efficient"):
            (self.repo / (name + ".sh")).write_bytes(self.shell)
            (self.repo / (name + ".cpp")).write_bytes(self.source)
        private = self.base / "private"
        private.mkdir()
        self.report = private / "Summary.pdf"
        self.report.write_bytes(self.pdf)
        (self.repo / "Summary.pdf").write_bytes(self.pdf)
        self.output = self.base / (TEAM + ".zip")

    def package(self, ids=None, report=None):
        return subprocess.run(
            [sys.executable, str(self.repo / "make_submission.py"),
             "--report", str(self.report if report is None else report),
             *(IDS if ids is None else ids)],
            cwd=self.base, capture_output=True, text=True, timeout=15,
        )

    def test_windows_shell_files_are_packaged_with_linux_line_endings(self):
        result = self.package()
        self.assertEqual(result.returncode, 0, result.stderr)
        with ZipFile(self.output) as archive:
            for name in ("basic.sh", "efficient.sh"):
                with self.subTest(name=name):
                    self.assertEqual(archive.read(f"{TEAM}/{name}"),
                                     b'#!/bin/bash\nprintf "test\\n"\n')

    def test_archive_marks_launchers_executable_on_linux(self):
        result = self.package()
        self.assertEqual(result.returncode, 0, result.stderr)
        with ZipFile(self.output) as archive:
            for name in ("basic.sh", "efficient.sh", "basic.cpp", "efficient.cpp", "Summary.pdf"):
                with self.subTest(name=name):
                    info = archive.getinfo(f"{TEAM}/{name}")
                    self.assertEqual(info.create_system, 3)
                    mode = info.external_attr >> 16
                    self.assertTrue(stat.S_ISREG(mode))
                    self.assertEqual(stat.S_IMODE(mode), 0o755 if name.endswith(".sh") else 0o644)

    def test_archive_contains_only_required_files_and_preserves_non_shell_bytes(self):
        (self.repo / "private_notes.txt").write_text("must not be included", encoding="utf-8")
        result = self.package()
        self.assertEqual(result.returncode, 0, result.stderr)
        with ZipFile(self.output) as archive:
            self.assertEqual(set(archive.namelist()), {
                f"{TEAM}/{name}" for name in
                ("basic.cpp", "efficient.cpp", "basic.sh", "efficient.sh", "Summary.pdf")
            })
            self.assertEqual(archive.read(f"{TEAM}/Summary.pdf"), self.pdf)
            self.assertEqual(archive.read(f"{TEAM}/basic.cpp"), self.source)
            self.assertEqual(archive.read(f"{TEAM}/efficient.cpp"), self.source)

    def test_existing_archive_is_never_overwritten(self):
        original = b"existing archive must survive"
        self.output.write_bytes(original)
        result = self.package()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_bytes(), original)

    def test_invalid_team_ids_are_rejected_without_creating_archive(self):
        for ids in (IDS[:3], IDS + ["1000000005", "1000000006", "1000000007"],
                    IDS[:3] + [IDS[0]], IDS[:3] + ["not-an-id"],
                    IDS[:3] + ["123456789"]):
            with self.subTest(ids=ids):
                result = self.package(ids=ids)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(list(self.base.glob("*.zip")), [])

    def test_repository_draft_cannot_be_selected_as_reviewed_report(self):
        result = self.package(report=self.repo / "Summary.pdf")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
