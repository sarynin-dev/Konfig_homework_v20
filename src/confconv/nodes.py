"""Узлы абстрактного синтаксического дерева конфигурации."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Union


@dataclass(frozen=True)
class NumberLiteral:
    """Числовой литерал вида ``[+-]?цифры.цифры`` (например, ``-0.5``).

    Значение хранится как :class:`decimal.Decimal`, чтобы не терять
    точность исходной записи.
    """

    value: Decimal


@dataclass(frozen=True)
class StringLiteral:
    """Строковый литерал ``@"..."`` (значение без ``@`` и кавычек)."""

    value: str


@dataclass(frozen=True)
class ArrayLiteral:
    """Массив ``[ значение, значение, ... ]``."""

    items: tuple["Value", ...]


@dataclass(frozen=True)
class ConstRef:
    """Вычисление константы на этапе трансляции: ``${имя}``."""

    name: str
    line: int
    column: int


Value = Union[NumberLiteral, StringLiteral, ArrayLiteral, ConstRef]


@dataclass(frozen=True)
class Declaration:
    """Объявление константы на этапе трансляции: ``var имя значение;``."""

    name: str
    value: Value
    line: int
    column: int
