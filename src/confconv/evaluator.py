"""Вычисление констант на этапе трансляции.

Объявления обрабатываются строго по порядку: выражение ``${имя}``
может ссылаться только на константу, объявленную ранее. Повторное
объявление константы с тем же именем запрещено.
"""

from copy import deepcopy
from decimal import Decimal
from typing import Union

from confconv.errors import ConfigSemanticError
from confconv.nodes import ArrayLiteral, ConstRef, Declaration, Value

Result = Union[Decimal, str, list["Result"]]


def evaluate(declarations: list[Declaration]) -> dict[str, Result]:
    """Вычислить значения всех констант.

    Возвращает словарь ``имя -> значение`` в порядке объявления.
    Числа представлены :class:`decimal.Decimal`, строки - :class:`str`,
    массивы - :class:`list`.

    Исключения:
        ConfigSemanticError: ссылка на необъявленную константу или
            повторное объявление константы.
    """
    environment: dict[str, Result] = {}
    declared_at: dict[str, Declaration] = {}
    for declaration in declarations:
        _check_not_declared(declaration, declared_at)
        environment[declaration.name] = _evaluate_value(
            declaration.value, environment
        )
        declared_at[declaration.name] = declaration
    return environment


def _check_not_declared(
    declaration: Declaration, declared_at: dict[str, Declaration]
) -> None:
    """Убедиться, что константа ещё не была объявлена."""
    previous = declared_at.get(declaration.name)
    if previous is None:
        return
    raise ConfigSemanticError(
        f"константа '{declaration.name}' уже объявлена "
        f"(строка {previous.line}, столбец {previous.column})",
        declaration.line,
        declaration.column,
    )


def _evaluate_value(node: Value, environment: dict[str, Result]) -> Result:
    """Рекурсивно вычислить значение узла."""
    if isinstance(node, ConstRef):
        return _resolve(node, environment)
    if isinstance(node, ArrayLiteral):
        return [_evaluate_value(item, environment) for item in node.items]
    return node.value


def _resolve(ref: ConstRef, environment: dict[str, Result]) -> Result:
    """Подставить значение ранее объявленной константы."""
    if ref.name not in environment:
        raise ConfigSemanticError(
            f"неизвестная константа '{ref.name}': константа должна быть "
            f"объявлена до использования",
            ref.line,
            ref.column,
        )
    return deepcopy(environment[ref.name])
