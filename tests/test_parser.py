"""Тесты синтаксического анализатора: все конструкции языка и ошибки."""

from decimal import Decimal

import pytest

from confconv import ConfigSyntaxError, parse
from confconv.nodes import NumberLiteral, StringLiteral
from helpers import parse_value, position


def num(text: str) -> NumberLiteral:
    """Создать ожидаемый числовой литерал."""
    return NumberLiteral(Decimal(text))


class TestEmptyInput:
    """Пустая конфигурация и конфигурация без объявлений."""

    @pytest.mark.parametrize("text", [
        "",
        "   \n\t\r\n  ",
        "#| только комментарий |#",
        "#| первый |# #| второй |#\n",
    ])
    def test_no_declarations(self, text):
        """Пустой текст, пробелы и комментарии дают пустой список."""
        assert parse(text) == []


class TestNumbers:
    """Числа: [+-]?цифры.цифры."""

    @pytest.mark.parametrize("text", [
        "1.0", "0.0", "3.14", "+2.5", "-3.75", "-0.0", "007.50",
        "123456789012345678901234567890.000000000000000000001",
    ])
    def test_valid_number(self, text):
        """Корректные числа преобразуются в Decimal без потери точности."""
        assert parse_value(text) == num(text)

    @pytest.mark.parametrize("text", [
        "5", ".5", "5.", "1e5", "1.5e3", "--1.0", "+.5", "+-1.0",
        "1,5", "0x1F", "- 1.0", "1. 5",
    ])
    def test_invalid_number(self, text):
        """Целые, экспоненциальные и неполные числа запрещены."""
        with pytest.raises(ConfigSyntaxError):
            parse_value(text)

    def test_integer_hint(self):
        """Для целого числа выдаётся подсказка о формате чисел."""
        with pytest.raises(ConfigSyntaxError) as info:
            parse("var x 42;")
        assert "некорректное число" in info.value.message
        assert position(info.value) == "1:7"


class TestStrings:
    """Строки: @"Это строка"."""

    @pytest.mark.parametrize(("text", "expected"), [
        ('@""', ""),
        ('@"Это строка"', "Это строка"),
        ('@"hello, world!"', "hello, world!"),
        ('@"#| не комментарий |#"', "#| не комментарий |#"),
        ('@"var x 1.0;"', "var x 1.0;"),
        ('@"${name}"', "${name}"),
        ('@"C:\\path\\file"', "C:\\path\\file"),
        ('@"tab\there"', "tab\there"),
        ('@"[1.0, 2.0]"', "[1.0, 2.0]"),
        ("@\"'одинарные'\"", "'одинарные'"),
    ])
    def test_valid_string(self, text, expected):
        """Содержимое строки берётся без изменений."""
        assert parse_value(text) == StringLiteral(expected)

    @pytest.mark.parametrize("text", [
        '"без собаки"', '@"незакрытая', "@'одинарные'",
        '@"перенос\nстроки"', '@ "пробел"', "@",
    ])
    def test_invalid_string(self, text):
        """Строки без @, незакрытые и многострочные запрещены."""
        with pytest.raises(ConfigSyntaxError):
            parse_value(text)

    def test_unclosed_string_message(self):
        """Для незакрытой строки выдаётся понятное сообщение."""
        with pytest.raises(ConfigSyntaxError) as info:
            parse('var s @"abc;\nvar t 1.0;')
        assert "незакрытая строка" in info.value.message
        assert position(info.value) == "1:7"


class TestNames:
    """Имена: [a-z][a-z0-9_]*."""

    @pytest.mark.parametrize("name", [
        "a", "abc", "a1", "a_b", "x_1_2_", "variable", "var_", "vars",
        "z9", "snake_case_name",
    ])
    def test_valid_name(self, name):
        """Допустимые имена констант."""
        (declaration,) = parse(f"var {name} 1.0;")
        assert declaration.name == name

    @pytest.mark.parametrize("name", [
        "Abc", "ABC", "1abc", "_abc", "aBc", "имя", "a-b", "a.b", "var",
    ])
    def test_invalid_name(self, name):
        """Заглавные буквы, цифра/подчёркивание в начале, var запрещены."""
        with pytest.raises(ConfigSyntaxError):
            parse(f"var {name} 1.0;")

    def test_keyword_message(self):
        """Ключевое слово var нельзя использовать как имя."""
        with pytest.raises(ConfigSyntaxError) as info:
            parse("var var 1.0;")
        assert "ключевое слово 'var'" in info.value.message
        assert "ожидалось: имя" in info.value.message

    def test_uppercase_message(self):
        """Для имени с заглавной буквы выдаётся подсказка."""
        with pytest.raises(ConfigSyntaxError) as info:
            parse("var Name 1.0;")
        assert "некорректное имя" in info.value.message
