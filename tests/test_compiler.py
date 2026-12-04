"""Проверки грамматики, вычислений и результата трансляции."""

import unittest
from pathlib import Path

from src.compiler import CompileError, compile_config


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class CompilerTests(unittest.TestCase):
    """Положительные и отрицательные сценарии варианта 10."""

    def test_scientific_notation(self):
        cases = {
            "4e2": "4.0e+2",
            "-12.25e-3": "-1.225e-2",
            "+8.E+2": "8.0e+2",
            "60.0E02": "6.00e+3",
            "-0e0": "-0.0e+0",
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(compile_config(source), expected + "\n")

    def test_nested_tables(self):
        source = "table(_outer1 => table(inner => 2e0,), yes => table())"
        expected = '"_outer1":\n  "inner": 2.0e+0\n"yes": {}\n'
        self.assertEqual(compile_config(source), expected)

    def test_empty_root_table(self):
        self.assertEqual(compile_config("table()"), "{}\n")

    def test_constant_order_and_all_operators(self):
        source = """
        Scale <- -2e0
        power <- ?{Scale 4 pow()}
        table(value => ?{power 20 max() 5e0 +})
        """
        self.assertEqual(compile_config(source), '"value": 2.5e+1\n')

    def test_pow_operand_order_and_signed_integer(self):
        self.assertEqual(compile_config("?{2 -3 pow()}"), "1.25e-1\n")

    def test_keyword_as_identifier(self):
        self.assertEqual(
            compile_config("table <- 3e0 table(table => ?{table})"),
            '"table": 3.0e+0\n',
        )

    def test_dictionary_constant_and_alias(self):
        source = """
        n <- 2e0
        data <- table(x => table(y => ?{n 3 +}))
        alias <- ?{data}
        ?{alias}
        """
        self.assertEqual(compile_config(source), '"x":\n  "y": 5.0e+0\n')

    def test_invalid_syntax(self):
        cases = (
            "", "1", "1.5", ".2e3", "2e", "2e++3", "2e0 3e0",
            "table(1x => 1e0)", "table(x <- 1e0)", "table(x => 1e0",
            "table(x => 1e0 y => 2e0)", "table(x => table(y => 1))",
            "n <-", "n <- 1e0", "?{}", "?{1 2 -}", "?{1 2 pow(}",
            "?{1 2 +", "?{1+2 +}", "?{1.5 2 +}",
        )
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaisesRegex(CompileError, "синтаксическая"):
                    compile_config(source)

    def test_invalid_calculations(self):
        cases = (
            ("?{missing}", "неизвестная константа"),
            ("x <- ?{y} y <- 1e0 ?{x}", "неизвестная константа"),
            ("?{1 +}", "нужны два аргумента"),
            ("?{1 2}", "ровно одно значение"),
            ("?{0 0 pow()}", "невозможно вычислить"),
            ("data <- table() ?{data 1 max()}", "числовые аргументы"),
            ("table(a => 1e0, a => 2e0)", "повторяющийся ключ"),
            ("a <- 1e0 a <- 2e0 ?{a}", "повторное объявление"),
        )
        for source, message in cases:
            with self.subTest(source=source):
                with self.assertRaisesRegex(CompileError, message):
                    compile_config(source)

    def test_error_coordinates(self):
        with self.assertRaisesRegex(CompileError, "строка 2, столбец 4"):
            compile_config("x <- 1e0\n?{ missing 1 +}")

    def test_examples(self):
        cases = (
            ("web.conf", '"health_timeout": 4.0e+0'),
            ("greenhouse.conf", '"day": 2.4e+1'),
            ("warehouse.conf", '"reserve": 1.28e+2'),
        )
        for filename, expected in cases:
            with self.subTest(filename=filename):
                source = (EXAMPLES / filename).read_text(encoding="utf-8")
                self.assertIn(expected, compile_config(source))
