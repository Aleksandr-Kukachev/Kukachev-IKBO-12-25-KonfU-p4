"""Интеграционные проверки командной строки на реальных файлах."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]


def run_cli(*arguments):
    """Запустить CLI отдельным процессом и получить его вывод."""
    return subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "src", *arguments],
        cwd=PROJECT, capture_output=True, encoding="utf-8", check=False,
    )


class CliTests(unittest.TestCase):
    """Проверки путей, кодов завершения и сохранности файлов."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.source = self.directory / "входной файл.conf"
        self.output = self.directory / "выходной файл.yaml"

    def test_conversion_from_utf8_bom(self):
        self.source.write_text("table(x => 1e2)", encoding="utf-8-sig")
        result = run_cli("-i", str(self.source), "-o", str(self.output))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.output.read_bytes(), b'"x": 1.0e+2\n')

    def test_syntax_error_preserves_output(self):
        self.source.write_text("table(x => 2)", encoding="utf-8")
        self.output.write_text("previous", encoding="utf-8")
        result = run_cli(
            "--input", str(self.source), "--output", str(self.output)
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("синтаксическая ошибка", result.stderr)
        self.assertIn("строка 1, столбец", result.stderr)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "previous")

    def test_missing_input_file(self):
        result = run_cli("-i", str(self.source), "-o", str(self.output))
        self.assertEqual(result.returncode, 1)
        self.assertIn("Ошибка", result.stderr)
        self.assertFalse(self.output.exists())

    def test_output_path_must_differ(self):
        self.source.write_text("1e0", encoding="utf-8")
        result = run_cli("-i", str(self.source), "-o", str(self.source))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.source.read_text(encoding="utf-8"), "1e0")

    def test_required_flags(self):
        result = run_cli("--input", str(self.source))
        self.assertEqual(result.returncode, 2)
        self.assertIn("--output", result.stderr)

    def test_unavailable_output_directory(self):
        self.source.write_text("1e0", encoding="utf-8")
        target = self.directory / "absent" / "output.yaml"
        result = run_cli("-i", str(self.source), "-o", str(target))
        self.assertEqual(result.returncode, 1)
        self.assertFalse(target.exists())
