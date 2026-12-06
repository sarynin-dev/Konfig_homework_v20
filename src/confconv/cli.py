"""Интерфейс командной строки транслятора.

Пример запуска::

    python -m confconv --input config.conf --output config.toml
"""

import argparse
import sys
from pathlib import Path

from confconv import __version__
from confconv.errors import ConfigError
from confconv.translator import translate

EXIT_OK = 0
EXIT_CONFIG_ERROR = 1
EXIT_USAGE_ERROR = 2

INPUT_ENCODING = "utf-8-sig"
OUTPUT_ENCODING = "utf-8"


def build_arg_parser() -> argparse.ArgumentParser:
    """Создать разборщик аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="confconv",
        add_help=False,
        description=(
            "Транслятор учебного конфигурационного языка (вариант 20) "
            "в формат TOML."
        ),
        epilog=(
            "Коды возврата: 0 - успех, 1 - ошибка в конфигурации, "
            "2 - ошибка аргументов или ввода-вывода."
        ),
    )
    parser.add_argument(
        "-i", "--input", required=True, metavar="ПУТЬ",
        help="путь к входному файлу на учебном конфигурационном языке",
    )
    parser.add_argument(
        "-o", "--output", required=True, metavar="ПУТЬ",
        help="путь к выходному файлу TOML (будет перезаписан)",
    )
    parser.add_argument(
        "-v", "--version", action="version",
        version=f"%(prog)s {__version__}",
        help="показать версию и выйти",
    )
    parser.add_argument(
        "-h", "--help", action="help",
        help="показать эту справку и выйти",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Точка входа: прочитать вход, транслировать, записать результат.

    Возвращает код завершения процесса (см. ``EXIT_*``).
    """
    args = build_arg_parser().parse_args(argv)
    try:
        text = Path(args.input).read_text(encoding=INPUT_ENCODING)
    except (OSError, UnicodeDecodeError) as exc:
        return _report(f"не удалось прочитать файл '{args.input}': "
                       f"{_reason(exc)}", EXIT_USAGE_ERROR)
    try:
        result = translate(text)
    except ConfigError as exc:
        return _report(exc.render(args.input, text), EXIT_CONFIG_ERROR,
                       prefix="")
    try:
        _write_output(Path(args.output), result)
    except OSError as exc:
        return _report(f"не удалось записать файл '{args.output}': "
                       f"{_reason(exc)}", EXIT_USAGE_ERROR)
    return EXIT_OK


def _write_output(path: Path, text: str) -> None:
    """Записать результат, создав при необходимости каталоги."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding=OUTPUT_ENCODING, newline="\n")


def _reason(exc: Exception) -> str:
    """Вернуть краткое описание причины ошибки ввода-вывода."""
    return getattr(exc, "strerror", None) or str(exc)


def _report(message: str, code: int, prefix: str = "ошибка: ") -> int:
    """Вывести сообщение об ошибке в stderr и вернуть код завершения."""
    stream = sys.stderr
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(errors="backslashreplace")
    print(f"{prefix}{message}", file=stream)
    return code


if __name__ == "__main__":
    sys.exit(main())
