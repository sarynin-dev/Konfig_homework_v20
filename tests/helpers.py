"""Общие вспомогательные функции для тестов."""

from confconv import ConfigError, parse
from confconv.nodes import Value


def position(error: ConfigError) -> str:
    """Вернуть позицию ошибки в виде строки ``"строка:столбец"``."""
    return f"{error.line}:{error.column}"


def parse_value(text: str) -> Value:
    """Разобрать объявление ``var x <text>;`` и вернуть узел значения."""
    (declaration,) = parse(f"var x {text};")
    return declaration.value
