"""Вычисление констант и подготовка результата трансляции."""

import operator
from decimal import Context, Decimal, DecimalException, localcontext

import pyparsing as pp

from .syntax import Expression, Number, Table, parse_document
from .yaml_output import render_yaml


PRECISION = 28
BINARY_OPERANDS = 2
STACK_RESULT = 1
OPERATIONS = {"+": operator.add, "pow()": operator.pow, "max()": max}


class CompileError(ValueError):
    """Ошибка исходного текста с привязкой к строке и столбцу."""

    def __init__(self, source, offset, message):
        """Вычислить координаты ошибки и сформировать сообщение."""
        self.line = pp.lineno(offset, source)
        self.column = pp.col(offset, source)
        location = f"строка {self.line}, столбец {self.column}"
        super().__init__(f"{location}: {message}")


def number_value(node, source):
    """Преобразовать литерал в конечное десятичное число."""
    try:
        return Decimal(node.text)
    except DecimalException as error:
        raise CompileError(
            source, node.offset, "число вне допустимого диапазона"
        ) from error


def apply_operation(token, stack, source):
    """Снять два числовых операнда и поместить результат в стек."""
    if len(stack) < BINARY_OPERANDS:
        message = f"для {token.text} нужны два аргумента"
        raise CompileError(source, token.offset, message)
    right = stack.pop()
    left = stack.pop()
    if not isinstance(left, Decimal) or not isinstance(right, Decimal):
        message = f"для {token.text} нужны числовые аргументы"
        raise CompileError(source, token.offset, message)
    try:
        result = OPERATIONS[token.text](left, right)
    except DecimalException as error:
        message = f"невозможно вычислить {token.text}"
        raise CompileError(source, token.offset, message) from error
    if not result.is_finite():
        raise CompileError(source, token.offset, "неконечный результат")
    stack.append(result)


def evaluate_expression(node, constants, source):
    """Вычислить постфиксное выражение слева направо."""
    stack = []
    for token in node.tokens:
        if isinstance(token, Number):
            stack.append(number_value(token, source))
        elif token.text in OPERATIONS:
            apply_operation(token, stack, source)
        elif token.text in constants:
            stack.append(constants[token.text])
        else:
            message = f"неизвестная константа «{token.text}»"
            raise CompileError(source, token.offset, message)
    if len(stack) != STACK_RESULT:
        message = "выражение должно давать ровно одно значение"
        raise CompileError(source, node.offset, message)
    return stack.pop()


def evaluate_table(node, constants, source):
    """Вычислить значения словаря и отклонить повторяющиеся ключи."""
    result = {}
    for entry in node.entries:
        if entry.key in result:
            message = f"повторяющийся ключ «{entry.key}»"
            raise CompileError(source, entry.offset, message)
        result[entry.key] = evaluate(entry.value, constants, source)
    return result


def evaluate(node, constants, source):
    """Получить число или словарь из узла дерева."""
    if isinstance(node, Table):
        return evaluate_table(node, constants, source)
    if isinstance(node, Expression):
        return evaluate_expression(node, constants, source)
    return number_value(node, source)


def compile_config(source):
    """Преобразовать исходный текст в YAML или сообщить об ошибке."""
    try:
        declarations, result = parse_document(source)
    except pp.ParseBaseException as error:
        message = f"синтаксическая ошибка ({error.msg})"
        raise CompileError(source, error.loc, message) from error
    constants = {}
    with localcontext(Context(prec=PRECISION)):
        for declaration in declarations:
            if declaration.name in constants:
                message = f"повторное объявление «{declaration.name}»"
                raise CompileError(source, declaration.offset, message)
            constants[declaration.name] = evaluate(
                declaration.value, constants, source
            )
        return render_yaml(evaluate(result, constants, source))
