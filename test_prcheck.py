"""Minimal, dependency-free self-test. Run: python -m unittest -v"""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from prcheck import (Change, _git, analyze, branch_commits, collect_changes,
                     detect_base, diff_text, format_report)


def git(cwd, *a):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True)


class GitHelperTest(unittest.TestCase):
    @mock.patch("prcheck.subprocess.run")
    def test_git_decodes_stdout_as_utf8(self, run):
        def fake_run(*args, **kwargs):
            if kwargs.get("encoding") != "utf-8":
                raise UnicodeDecodeError("gbk", b"\x94", 0, 1, "invalid byte")
            return subprocess.CompletedProcess(
                args[0], 0, stdout="rule — ok\n", stderr="")

        run.side_effect = fake_run

        self.assertEqual(_git("diff", "HEAD"), "rule — ok")
        self.assertEqual(run.call_args.kwargs["errors"], "replace")


class PrcheckTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        git(self.d, "init", "-q")
        git(self.d, "config", "user.email", "t@example.com")
        git(self.d, "config", "user.name", "Tester")
        git(self.d, "checkout", "-q", "-b", "main")
        (pathlib.Path(self.d) / "readme.md").write_text("hi\n")
        git(self.d, "add", "-A")
        git(self.d, "commit", "-qm", "init")
        git(self.d, "checkout", "-q", "-b", "feature")

    def _run(self):
        old = os.getcwd()
        os.chdir(self.d)
        try:
            base = detect_base(None)
            self.assertIsNotNone(base)
            ch = collect_changes(base)
            return analyze(ch, diff_text(base), branch_commits(base))
        finally:
            os.chdir(old)

    def test_flags_secret_missing_tests_and_debug(self):
        (pathlib.Path(self.d) / "app.py").write_text(
            'KEY = "sk-ant-ABCDEFGHIJKLMNOP1234567890"\nprint("debug here")\n')
        git(self.d, "add", "-A")
        git(self.d, "commit", "-qm", "add app feature for users")
        checks, stats = self._run()
        titles = {c.title for c in checks}
        self.assertIn("No tests touched", titles)
        self.assertIn("Possible secret in diff", titles)
        self.assertIn("Possible leftover debug output", titles)
        self.assertEqual(stats["files"], 1)

    def test_clean_change_with_tests_passes(self):
        (pathlib.Path(self.d) / "core.py").write_text("def add(a, b):\n    return a + b\n")
        (pathlib.Path(self.d) / "test_core.py").write_text(
            "from core import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n")
        git(self.d, "add", "-A")
        git(self.d, "commit", "-qm", "add add() helper with a test")
        checks, _ = self._run()
        level = {c.title: c.level for c in checks}
        self.assertEqual(level.get("Tests included"), "pass")
        self.assertEqual(level.get("No obvious secrets"), "pass")

    def test_conflict_markers_flagged(self):
        (pathlib.Path(self.d) / "merge.txt").write_text("a\n<<<<<<< HEAD\nb\n=======\nc\n>>>>>>> x\n")
        git(self.d, "add", "-A")
        git(self.d, "commit", "-qm", "oops left conflict markers")
        checks, _ = self._run()
        self.assertIn("Merge-conflict markers", {c.title for c in checks})

    def test_dependency_files_are_called_out(self):
        checks, _ = analyze(
            [Change("pyproject.toml", 2, 1), Change("requirements-dev.txt", 1, 0)],
            "",
            ["update test dependencies"],
        )

        dependency = next(c for c in checks if c.title == "Dependency files changed")
        self.assertEqual(dependency.level, "info")
        self.assertIn("pyproject.toml", dependency.detail)
        self.assertIn("requirements-dev.txt", dependency.detail)

    def test_review_sensitive_paths_are_called_out(self):
        checks, _ = analyze(
            [Change("src/auth/token.py", 12, 3), Change("migrations/0042_users.sql", 8, 0)],
            "",
            ["change authentication flow"],
        )

        sensitive = next(c for c in checks if c.title == "Review-sensitive area changed")
        self.assertEqual(sensitive.level, "info")
        self.assertIn("src/auth/token.py", sensitive.detail)
        self.assertIn("migrations/0042_users.sql", sensitive.detail)

    def test_terminal_report_is_ascii_safe(self):
        changes = [Change("src/app.py", 3, 0)]
        checks, stats = analyze(changes, '+print("debug")\n', [])

        format_report("main", checks, stats).encode("ascii")


if __name__ == "__main__":
    unittest.main()
