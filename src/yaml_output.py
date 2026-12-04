"""Запись чисел и словарей в YAML."""

import json


INDENT = "  "


def render_number(number):
    """Оформить Decimal как число YAML в экспоненциальной записи."""
    mantissa, exponent = format(number, "e").split("e")
    if "." not in mantissa:
        mantissa += ".0"
    return f"{mantissa}e{exponent}"


def yaml_lines(value, indent=""):
    """Сформировать строки YAML для числа или словаря."""
    if not isinstance(value, dict):
        yield indent + render_number(value)
        return
    if not value:
        yield indent + "{}"
        return
    for name, child in value.items():
        key = indent + json.dumps(name) + ":"
        if isinstance(child, dict) and child:
            yield key
            yield from yaml_lines(child, indent + INDENT)
        else:
            yield key + " " + next(yaml_lines(child))


def render_yaml(value):
    """Вернуть YAML-документ с завершающим переводом строки."""
    return "\n".join(yaml_lines(value)) + "\n"
