"""Сквозные тесты трансляции: все конструкции вместе."""

import tomllib

import pytest

from confconv import ConfigSemanticError, ConfigSyntaxError, translate

FULL_PROGRAM = """\
#|
  Все конструкции языка
  с учётом вложенности.
|#
var pi 3.14159;
var neg -0.5;
var plus +10.25;
var title @"Конфигурация \\ #| не комментарий |#";
var empty [];
var flat [1.0, @"два", ${pi}];
var nested [ #| комментарий внутри |# [${neg}, []], [[${title}]] ];
var copy ${nested};
var mix [${flat}, ${copy}, @"конец"];
"""

FULL_TOML = """\
pi = 3.14159
neg = -0.5
plus = 10.25
title = "Конфигурация \\\\ #| не комментарий |#"
empty = []
flat = [1.0, "два", 3.14159]
nested = [[-0.5, []], [["Конфигурация \\\\ #| не комментарий |#"]]]
copy = [[-0.5, []], [["Конфигурация \\\\ #| не комментарий |#"]]]
mix = [
    [1.0, "два", 3.14159],
    [[-0.5, []], [["Конфигурация \\\\ #| не комментарий |#"]]],
    "конец",
]
"""


def test_full_program_text():
    """Полная программа транслируется в ожидаемый текст TOML."""
    assert translate(FULL_PROGRAM) == FULL_TOML


def test_full_program_is_valid_toml():
    """Результат - корректный TOML с ожидаемыми значениями."""
    data = tomllib.loads(translate(FULL_PROGRAM))
    title = "Конфигурация \\ #| не комментарий |#"
    nested = [[-0.5, []], [[title]]]
    assert data == {
        "pi": 3.14159,
        "neg": -0.5,
        "plus": 10.25,
        "title": title,
        "empty": [],
        "flat": [1.0, "два", 3.14159],
        "nested": nested,
        "copy": nested,
        "mix": [[1.0, "два", 3.14159], nested, "конец"],
    }


def test_empty_program():
    """Пустая программа даёт пустой TOML-документ."""
    assert translate("") == ""


@pytest.mark.parametrize(("text", "error"), [
    ("var a 1;", ConfigSyntaxError),
    ("var a [1.0,];", ConfigSyntaxError),
    ("var a ${b};", ConfigSemanticError),
    ("var a 1.0; var a 1.0;", ConfigSemanticError),
])
def test_errors(text, error):
    """Синтаксические и семантические ошибки различаются по типу."""
    with pytest.raises(error):
        translate(text)
