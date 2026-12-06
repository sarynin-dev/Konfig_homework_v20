"""Сериализация вычисленных значений конфигурации в формат TOML.

Каждая константа записывается отдельной парой ``ключ = значение``
верхнего уровня документа TOML (спецификация TOML v1.0.0):

* числа - как значения типа float (``3.14``, ``-0.5``);
* строки - как базовые строки в двойных кавычках с экранированием;
* массивы - как массивы TOML с произвольной вложенностью. Массив
  записывается в одну строку, если она не длиннее ``MAX_LINE_WIDTH``
  символов, иначе - по одному элементу на строке с отступом.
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

MAX_LINE_WIDTH = 79
INDENT = "    "


def dumps(data: Mapping[str, object]) -> str:
    """Преобразовать словарь ``имя -> значение`` в текст TOML.

    Поддерживаемые типы значений: :class:`decimal.Decimal`,
    :class:`int`, :class:`float`, :class:`str`, :class:`list`
    и :class:`tuple` (с произвольной вложенностью).
    """
    return "".join(
        _format_pair(key, value) for key, value in data.items()
    )


def _format_pair(key: str, value: object) -> str:
    """Записать строку (или несколько строк) ``ключ = значение``."""
    prefix = f"{format_key(key)} = "
    return f"{prefix}{format_pretty(value, len(prefix))}\n"


def format_key(key: str) -> str:
    """Записать ключ: «голым», если возможно, иначе в кавычках."""
    if BARE_KEY.fullmatch(key):
        return key
    return format_string(key)


def format_pretty(value: object, offset: int = 0, depth: int = 0) -> str:
    """Записать значение, перенося длинные массивы на несколько строк.

    Аргументы:
        value: записываемое значение;
        offset: число символов, уже занятых в текущей строке;
        depth: уровень вложенности (определяет величину отступа).
    """
    inline = format_value(value)
    fits = offset + len(inline) <= MAX_LINE_WIDTH
    if fits or not isinstance(value, (list, tuple)) or not value:
        return inline
    inner = INDENT * (depth + 1)
    items = "".join(
        f"{inner}{format_pretty(item, len(inner) + 1, depth + 1)},\n"
        for item in value
    )
    return f"[\n{items}{INDENT * depth}]"


def format_value(value: object) -> str:
    """Записать значение в синтаксисе TOML в одну строку.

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
    """Записать встроенный (однострочный) массив TOML."""
    return "[" + ", ".join(format_value(item) for item in items) + "]"


def _escape_char(char: str) -> str:
    """Экранировать символ, недопустимый в базовой строке TOML."""
    if char in ESCAPES:
        return ESCAPES[char]
    if unicodedata.category(char) == CONTROL_CATEGORY:
        return f"\\u{ord(char):04X}"
    return char
