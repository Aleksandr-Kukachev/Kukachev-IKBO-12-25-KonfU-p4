"""Грамматика pyparsing и узлы синтаксического дерева."""

from dataclasses import dataclass

import pyparsing as pp


@dataclass(frozen=True)
class Number:
    """Числовой литерал и его смещение в исходном тексте."""

    text: str
    offset: int


@dataclass(frozen=True)
class Word:
    """Ссылка на константу или оператор постфиксного выражения."""

    text: str
    offset: int


@dataclass(frozen=True)
class Expression:
    """Постфиксное выражение и его позиция для диагностики."""

    tokens: tuple
    offset: int


@dataclass(frozen=True)
class Entry:
    """Ключ и значение элемента словаря."""

    key: str
    value: object
    offset: int


@dataclass(frozen=True)
class Table:
    """Последовательность элементов словаря."""

    entries: tuple


@dataclass(frozen=True)
class Declaration:
    """Имя константы, её значение и позиция объявления."""

    name: str
    value: object
    offset: int


SCIENTIFIC = r"[+-]?[0-9]+\.?[0-9]*[eE][+-]?[0-9]+"
INTEGER = r"[+-]?[0-9]+"
NAME = r"[_a-zA-Z][_a-zA-Z0-9]*"
TOKEN_END = r"(?=\s|})"


def parse_number(source, offset, tokens):
    """Сохранить лексему числа и её исходную позицию."""
    return Number(tokens[0], offset)


def parse_word(source, offset, tokens):
    """Сохранить оператор или имя и его исходную позицию."""
    return Word(tokens[0], offset)


def parse_expression(source, offset, tokens):
    """Собрать последовательность токенов выражения."""
    return Expression(tuple(tokens), offset)


def parse_entry(source, offset, tokens):
    """Собрать пару ключа и значения."""
    return Entry(tokens[0], tokens[1], offset)


def parse_table(source, offset, tokens):
    """Собрать словарь с сохранением порядка ключей."""
    return Table(tuple(tokens))


def parse_declaration(source, offset, tokens):
    """Собрать объявление константы."""
    return Declaration(tokens[0], tokens[1], offset)


def expression_rule():
    """Описать операнды и операции внутри ?{...}."""
    number = pp.Regex(
        rf"(?:{SCIENTIFIC}|{INTEGER}){TOKEN_END}"
    ).set_parse_action(parse_number)
    word = pp.Regex(
        rf"(?:pow\(\)|max\(\)|\+|{NAME}){TOKEN_END}"
    ).set_parse_action(parse_word)
    operands = pp.OneOrMore(number | word)
    expression = pp.Suppress("?{") - operands - pp.Suppress("}")
    return expression.set_parse_action(parse_expression)


def document_rule():
    """Построить рекурсивную грамматику одного документа."""
    name = pp.Regex(NAME).set_name("имя")
    number = pp.Regex(SCIENTIFIC).set_parse_action(parse_number)
    value = pp.Forward()
    entry = (name - pp.Suppress("=>") - value).set_parse_action(parse_entry)
    entries = pp.DelimitedList(entry, allow_trailing_delim=True)
    table_start = pp.Suppress(pp.Keyword("table") + "(")
    table = table_start - pp.Optional(entries) - pp.Suppress(")")
    table.set_parse_action(parse_table)
    value <<= table | expression_rule() | number
    declaration = (name + pp.Suppress("<-")) - value
    declaration.set_parse_action(parse_declaration)
    return (declaration[...] + value).parse_with_tabs()


DOCUMENT = document_rule()


def parse_document(source):
    """Разобрать весь документ и отделить объявления от итогового узла."""
    *declarations, value = DOCUMENT.parse_string(source, parse_all=True)
    return declarations, value
