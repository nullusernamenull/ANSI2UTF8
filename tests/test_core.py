from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from ansi2utf8.core import convert_file, convert_tree, iter_source_files


class ConvertCoreTests(unittest.TestCase):
    def test_convert_gb2312_source_to_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "main.c"
            text = "int main(void) { return 0; } /* 中文注释 */\n"
            path.write_bytes(text.encode("gb2312"))

            result = convert_file(path)

            self.assertEqual(result.status, "converted")
            self.assertEqual(path.read_bytes(), text.encode("utf-8"))
            self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_skip_existing_utf8_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "main.h"
            original = '#define NAME "中文"\n'.encode("utf-8")
            path.write_bytes(original)

            result = convert_file(path)

            self.assertEqual(result.status, "utf8")
            self.assertEqual(path.read_bytes(), original)

    def test_dry_run_does_not_write_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "main.c"
            original = 'char *s = "中文";\n'.encode("gb2312")
            path.write_bytes(original)

            result = convert_file(path, dry_run=True)

            self.assertEqual(result.status, "would_convert")
            self.assertEqual(path.read_bytes(), original)

    def test_backup_is_created_before_conversion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "main.c"
            original = "/* 中文 */\n".encode("gb2312")
            path.write_bytes(original)

            result = convert_file(path, backup=True)

            self.assertEqual(result.status, "converted")
            self.assertEqual((Path(tmp) / "main.c.bak").read_bytes(), original)
            self.assertEqual(path.read_text(encoding="utf-8"), "/* 中文 */\n")

    def test_tree_scans_only_selected_source_extensions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.c").write_bytes("/* 中文 */\n".encode("gb2312"))
            (root / "readme.txt").write_bytes("/* 中文 */\n".encode("gb2312"))
            (root / ".hidden").mkdir()
            (root / ".hidden" / "ignored.c").write_bytes("/* 中文 */\n".encode("gb2312"))

            files = [path.name for path in iter_source_files(root)]
            results = convert_tree(root)

            self.assertEqual(files, ["main.c"])
            self.assertEqual([result.status for result in results], ["converted"])
            self.assertNotEqual(
                (root / "readme.txt").read_bytes(),
                "/* 中文 */\n".encode("utf-8"),
            )


if __name__ == "__main__":
    unittest.main()
