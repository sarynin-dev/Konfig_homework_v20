"""Тесты синтаксиса составных конструкций: массивы, константы, комментарии.

Проверяется в том числе произвольная вложенность конструкций.
"""

from decimal import Decimal

import pytest

from confconv import ConfigSyntaxError, parse
from confconv.nodes import ArrayLiteral, ConstRef, Declaration
from confconv.nodes import NumberLiteral, StringLiteral
from helpers import parse_value, position

DEEP_NESTING = 50


def num(text: str) -> NumberLiteral:
    """Создать ожидаемый числовой литерал."""
    return NumberLiteral(Decimal(text))


def arr(*items) -> ArrayLiteral:
    """Создать ожидаемый массив."""
    return ArrayLiteral(tuple(items))


def strip_positions(node):
    """Заменить позиции в ConstRef нулями для сравнения структуры."""
    if isinstance(node, ConstRef):
        return ConstRef(node.name, 0, 0)
    if isinstance(node, ArrayLiteral):
        return arr(*(strip_positions(item) for item in node.items))
    return node


def ref(name: str) -> ConstRef:
    """Создать ожидаемую ссылку на константу без позиции."""
    return ConstRef(name, 0, 0)


class TestArrays:
    """Массивы: [ значение, значение, ... ]."""

    @pytest.mark.parametrize(("text", "expected"), [
        ("[]", arr()),
        ("[ ]", arr()),
        ("[1.0]", arr(num("1.0"))),
        ("[1.0, 2.0, 3.0]", arr(num("1.0"), num("2.0"), num("3.0"))),
        ('[ @"a" , -1.5 ]', arr(StringLiteral("a"), num("-1.5"))),
        ("[[]]", arr(arr())),
        ("[[1.0], [2.0, [3.0]]]",
         arr(arr(num("1.0")), arr(num("2.0"), arr(num("3.0"))))),
        ('[\n  1.0,\n  @"x",\n  []\n]',
         arr(num("1.0"), StringLiteral("x"), arr())),
    ])
    def test_valid_array(self, text, expected):
        """Пустые, плоские, разнотипные и вложенные массивы."""
        assert parse_value(text) == expected

    def test_deep_nesting(self):
        """Глубоко вложенные массивы разбираются корректно."""
        text = "[" * DEEP_NESTING + "1.0" + "]" * DEEP_NESTING
        expected = num("1.0")
        for _ in range(DEEP_NESTING):
            expected = arr(expected)
        assert parse_value(text) == expected

    @pytest.mark.parametrize("text", [
        "[1.0,]", "[,]", "[,1.0]", "[1.0 2.0]", "[1.0,,2.0]", "[1.0",
        "1.0]", "[[1.0]", "[1.0]]", "(1.0)", "{1.0}", "[1.0; 2.0]",
    ])
    def test_invalid_array(self, text):
        """Лишние/пропущенные запятые и скобки - синтаксические ошибки."""
        with pytest.raises(ConfigSyntaxError):
            parse_value(text)

    def test_missing_comma_message(self):
        """Сообщение о пропущенной запятой перечисляет ожидаемое."""
        with pytest.raises(ConfigSyntaxError) as info:
            parse("var a [1.0 2.0];")
        assert "ожидалось: ']', ','" in info.value.message
        assert position(info.value) == "1:12"


class TestConstRefs:
    """Вычисление констант: ${имя}."""

    def test_simple_ref(self):
        """Ссылка сохраняет имя и позицию."""
        assert parse_value("${pi}") == ConstRef("pi", 1, 9)

    @pytest.mark.parametrize(("text", "expected"), [
        ("${ pi }", ref("pi")),
        ("${a_1}", ref("a_1")),
        ("[${a}, ${b}]", arr(ref("a"), ref("b"))),
        ('[${a}, [${b}, @"s", [1.0]]]',
         arr(ref("a"), arr(ref("b"), StringLiteral("s"), arr(num("1.0"))))),
    ])
    def test_refs_in_values(self, text, expected):
        """Ссылки допустимы везде, где допустимо значение."""
        assert strip_positions(parse_value(text)) == expected

    @pytest.mark.parametrize("text", [
        "$a", "${}", "${A}", "${1.0}", "${a", "$ {a}", "${var}",
        "${a b}", '${@"a"}', "${[a]}", "{a}", "${${a}}",
    ])
    def test_invalid_ref(self, text):
        """Некорректная запись вычисления константы."""
        with pytest.raises(ConfigSyntaxError):
            parse_value(text)


class TestDeclarations:
    """Объявления констант: var имя значение;."""

    def test_several_declarations(self):
        """Несколько объявлений сохраняют порядок и позиции."""
        text = 'var a 1.0;\nvar b @"x";\n  var c [${a}];'
        assert parse(text) == [
            Declaration("a", num("1.0"), 1, 5),
            Declaration("b", StringLiteral("x"), 2, 5),
            Declaration("c", arr(ConstRef("a", 3, 12)), 3, 7),
        ]

    def test_declaration_across_lines(self):
        """Части объявления могут быть на разных строках."""
        (declaration,) = parse("var\n  x\n  1.0\n;")
        assert declaration == Declaration("x", num("1.0"), 2, 3)

    def test_declarations_on_one_line(self):
        """Несколько объявлений в одной строке."""
        names = [d.name for d in parse("var a 1.0;var b 2.0; var c 3.0;")]
        assert names == ["a", "b", "c"]

    @pytest.mark.parametrize("text", [
        "var x 1.0", "var x;", "var 1.0;", "var;", "var", "x 1.0;",
        "VAR x 1.0;", "1.0;", "var x 1.0;;", "varx 1.0;",
        "var x = 1.0;", "var x 1.0 2.0;", "var x y;", ";",
    ])
    def test_invalid_declaration(self, text):
        """Пропущенные части объявления и лишние токены."""
        with pytest.raises(ConfigSyntaxError):
            parse(text)

    def test_missing_semicolon_at_eof(self):
        """Конец файла без ';' - ошибка в позиции конца файла."""
        with pytest.raises(ConfigSyntaxError) as info:
            parse("var a 1.0;\nvar b 2.0\n")
        assert "неожиданный конец файла" in info.value.message
        assert "ожидалось: ';'" in info.value.message
        assert position(info.value) == "3:1"

    def test_missing_semicolon_before_var(self):
        """Пропущенная ';' между объявлениями."""
        with pytest.raises(ConfigSyntaxError) as info:
            parse("var a 1.0\nvar b 2.0;")
        assert "ключевое слово 'var'" in info.value.message
        assert position(info.value) == "2:1"
