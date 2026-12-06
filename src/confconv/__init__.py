"""Транслятор учебного конфигурационного языка (вариант 20) в TOML.

Пакет предоставляет:

* :func:`translate` - преобразование текста конфигурации в текст TOML;
* :func:`parse` - построение списка объявлений (синтаксический разбор);
* :func:`evaluate` - вычисление констант на этапе трансляции;
* :func:`dumps` - сериализацию вычисленных значений в TOML;
* исключения :class:`ConfigError`, :class:`ConfigSyntaxError`,
  :class:`ConfigSemanticError`.
"""

from confconv.errors import ConfigError, ConfigSemanticError
from confconv.errors import ConfigSyntaxError
from confconv.evaluator import evaluate
from confconv.parser import parse
from confconv.toml_writer import dumps
from confconv.translator import translate

__all__ = [
    "ConfigError",
    "ConfigSemanticError",
    "ConfigSyntaxError",
    "dumps",
    "evaluate",
    "parse",
    "translate",
]

__version__ = "1.0.0"
