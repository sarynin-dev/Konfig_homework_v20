"""Сериализация вычисленных значений конфигурации в формат TOML.

Каждая константа записывается отдельной парой ``ключ = значение``
верхнего уровня документа TOML (спецификация TOML v1.0.0):

* числа - как значения типа float (``3.14``, ``-0.5``);
* строки - как базовые строки в двойных кавычках с экранированием;
* массивы - как встроенные (inline) массивы, допускается вложенность.
"""

import re
import unicodedata
from collections.abc import Mapping
from decimal import Decimal

BARE_KEY = re.compile(r"[A-Za-z0-9_-]+")

ESCAPES = {
    '"': '\\"',
    "\\": "\\\\",
    "\b": "\\b",
    "\t": "\\t",
    "\n": "\\n",
    "\f": "\\f",
    "\r": "\\r",
}

CONTROL_CATEGORY = "Cc"


def dumps(data: Mapping[str, object]) -> str:
    """Преобразовать словарь ``имя -> значение`` в текст TOML.

    Поддерживаемые типы значений: :class:`decimal.Decimal`,
    :class:`int`, :class:`float`, :class:`str`, :class:`list`
    и :class:`tuple` (с произвольной вложенностью).
    """
    lines = [
        f"{format_key(key)} = {format_value(value)}"
        for key, value in data.items()
    ]
    return "".join(f"{line}\n" for line in lines)


def format_key(key: str) -> str:
    """Записать ключ: «голым», если возможно, иначе в кавычках."""
    if BARE_KEY.fullmatch(key):
        return key
    return format_string(key)


def format_value(value: object) -> str:
    """Записать значение в синтаксисе TOML.

    Исключения:
        TypeError: тип значения не поддерживается.
    """
    if isinstance(value, bool):
        raise TypeError("логические значения не поддерживаются")
    if isinstance(value, (Decimal, int, float)):
        return format_number(Decimal(str(value)))
    if isinstance(value, str):
        return format_string(value)
    if isinstance(value, (list, tuple)):
        return format_array(value)
    raise TypeError(f"неподдерживаемый тип значения: {type(value)!r}")


def format_number(value: Decimal) -> str:
    """Записать число как float TOML без потери точности.

    Исключения:
        ValueError: число не является конечным (``NaN``, ``Infinity``).
    """
    if not value.is_finite():
        raise ValueError(f"недопустимое число: {value}")
    text = format(value, "f")
    if "." not in text:
        text += ".0"
    return text


def format_string(value: str) -> str:
    """Записать базовую строку TOML с необходимым экранированием."""
    escaped = "".join(_escape_char(char) for char in value)
    return f'"{escaped}"'


def format_array(items: list | tuple) -> str:
    """Записать встроенный массив TOML."""
    return "[" + ", ".join(format_value(item) for item in items) + "]"


def _escape_char(char: str) -> str:
    """Экранировать символ, недопустимый в базовой строке TOML."""
    if char in ESCAPES:
        return ESCAPES[char]
    if unicodedata.category(char) == CONTROL_CATEGORY:
        return f"\\u{ord(char):04X}"
    return char
