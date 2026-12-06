"""Полный цикл трансляции: текст конфигурации -> текст TOML."""

from confconv.evaluator import evaluate
from confconv.parser import parse
from confconv.toml_writer import dumps


def translate(text: str) -> str:
    """Транслировать текст учебного конфигурационного языка в TOML.

    Этапы: синтаксический разбор, вычисление констант, сериализация.

    Исключения:
        ConfigSyntaxError: синтаксическая ошибка во входном тексте.
        ConfigSemanticError: ошибка при вычислении констант.
    """
    return dumps(evaluate(parse(text)))
