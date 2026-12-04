"""Командная строка транслятора и безопасная запись результата."""

import argparse
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from .compiler import CompileError, compile_config


ENCODING = "utf-8"
EXIT_ERROR = 1


def parse_arguments(arguments=None):
    """Прочитать обязательные пути входного и выходного файлов."""
    parser = argparse.ArgumentParser(
        prog="variant-10",
        description="Преобразование учебной конфигурации в YAML.",
    )
    parser.add_argument(
        "-i", "--input", type=Path, required=True, help="входной файл UTF-8"
    )
    parser.add_argument(
        "-o", "--output", type=Path, required=True, help="выходной файл YAML"
    )
    return parser.parse_args(arguments)


def write_output(path, data):
    """Заменить выходной файл только после полной записи результата."""
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding=ENCODING, newline="\n",
            dir=path.parent, delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(data)
        temporary_path.replace(path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def convert_file(input_path, output_path):
    """Проверить пути, транслировать вход и записать YAML."""
    same_path = input_path.resolve() == output_path.resolve()
    if same_path or (output_path.exists() and input_path.samefile(output_path)):
        raise ValueError("входной и выходной файлы должны различаться")
    source = input_path.read_text(encoding="utf-8-sig")
    write_output(output_path, compile_config(source))


def main(arguments=None):
    """Запустить трансляцию и вернуть код завершения для оболочки."""
    options = parse_arguments(arguments)
    try:
        convert_file(options.input, options.output)
    except CompileError as error:
        print(f"{options.input}: {error}", file=sys.stderr)
        return EXIT_ERROR
    except RecursionError:
        print("Ошибка: слишком глубокая вложенность.", file=sys.stderr)
        return EXIT_ERROR
    except (OSError, ValueError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return EXIT_ERROR
    return 0


if __name__ == "__main__":
    sys.exit(main())
