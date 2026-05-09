from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from ansi2utf8.cli import main


class CliTests(unittest.TestCase):
    def test_check_returns_one_when_conversion_is_needed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "main.c"
            path.write_bytes("/* 中文 */\n".encode("gb2312"))
            stdout = StringIO()

            with redirect_stdout(stdout):
                code = main(["--check", tmp])

            self.assertEqual(code, 1)
            self.assertIn("[would convert] main.c", stdout.getvalue())
            self.assertEqual(path.read_bytes(), "/* 中文 */\n".encode("gb2312"))

    def test_invalid_root_returns_two(self) -> None:
        stderr = StringIO()

        with redirect_stderr(stderr):
            code = main(["Z:/path/that/does/not/exist"])

        self.assertEqual(code, 2)
        self.assertIn("root does not exist", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
