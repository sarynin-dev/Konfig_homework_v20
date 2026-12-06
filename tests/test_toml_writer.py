"""Тесты сериализации значений в TOML."""

import tomllib
from decimal import Decimal

import pytest

from confconv import dumps
from confconv.toml_writer import MAX_LINE_WIDTH, format_key
from confconv.toml_writer import format_number, format_string
from confconv.toml_writer import format_value


class TestNumbers:
    """Запись чисел как float TOML."""

    @pytest.mark.parametrize(("value", "expected"), [
        (Decimal("3.14"), "3.14"),
        (Decimal("-0.5"), "-0.5"),
        (Decimal("+2.5"), "2.5"),
        (Decimal("-0.0"), "-0.0"),
        (Decimal("007.50"), "7.50"),
        (Decimal("0.0000001"), "0.0000001"),
        (Decimal("12345678901234567890.5"), "12345678901234567890.5"),
        (Decimal("5"), "5.0"),
    ])
    def test_number(self, value, expected):
        """Числа записываются без экспоненты и ведущих нулей."""
        assert format_number(value) == expected

    @pytest.mark.parametrize(("value", "expected"), [
        (2, "2.0"), (0.25, "0.25"),
    ])
    def test_python_numbers(self, value, expected):
        """Типы int и float также поддерживаются."""
        assert format_value(value) == expected

    @pytest.mark.parametrize("text", ["NaN", "Infinity", "-Infinity"])
    def test_non_finite(self, text):
        """Значения NaN и бесконечности не записываются."""
        with pytest.raises(ValueError):
            format_number(Decimal(text))


class TestStrings:
    """Запись базовых строк TOML."""

    @pytest.mark.parametrize(("value", "expected"), [
        ("", '""'),
        ("abc", '"abc"'),
        ("Привет, мир", '"Привет, мир"'),
        ('a"b', '"a\\"b"'),
        ("C:\\dir", '"C:\\\\dir"'),
        ("a\tb", '"a\\tb"'),
        ("a\nb\rc", '"a\\nb\\rc"'),
        ("\b\f", '"\\b\\f"'),
        ("\x01\x1f\x7f", '"\\u0001\\u001F\\u007F"'),
        ("#| |# ${x}", '"#| |# ${x}"'),
    ])
    def test_escaping(self, value, expected):
        """Спецсимволы экранируются, Unicode сохраняется."""
        assert format_string(value) == expected

    @pytest.mark.parametrize("value", [
        'a"b', "C:\\dir", "\x00\x7f\t\n", "эмодзи 🙂",
    ])
    def test_roundtrip(self, value):
        """Модуль tomllib читает строку обратно без изменений."""
        assert tomllib.loads(f"k = {format_string(value)}") == {"k": value}


class TestKeysAndValues:
    """Ключи, массивы и документ целиком."""

    @pytest.mark.parametrize(("key", "expected"), [
        ("name", "name"), ("a_1", "a_1"), ("with space", '"with space"'),
    ])
    def test_key(self, key, expected):
        """Ключи записываются «голыми» или в кавычках."""
        assert format_key(key) == expected

    def test_nested_array(self):
        """Вложенные и пустые массивы."""
        value = [Decimal("1.0"), ["a", []], [[Decimal("-2.5")]]]
        assert format_value(value) == '[1.0, ["a", []], [[-2.5]]]'

    @pytest.mark.parametrize("value", [True, None, {"a": 1}, object()])
    def test_unsupported_type(self, value):
        """Неподдерживаемые типы вызывают TypeError."""
        with pytest.raises(TypeError):
            format_value(value)

    def test_dumps(self):
        """Документ: пары ключ = значение в исходном порядке."""
        data = {"b": Decimal("1.0"), "a": "x", "c": [Decimal("2.0")]}
        assert dumps(data) == 'b = 1.0\na = "x"\nc = [2.0]\n'

    def test_dumps_empty(self):
        """Пустой словарь даёт пустой документ."""
        assert dumps({}) == ""


class TestLongArrays:
    """Перенос длинных массивов на несколько строк."""

    def test_long_array_is_wrapped(self):
        """Массив длиннее MAX_LINE_WIDTH записывается по элементу."""
        items = [f"элемент номер {index}" for index in range(10)]
        text = dumps({"items": items})
        assert text.startswith("items = [\n    \"элемент номер 0\",\n")
        assert text.endswith("    \"элемент номер 9\",\n]\n")
        assert tomllib.loads(text) == {"items": items}

    def test_nested_wrapping(self):
        """Вложенные длинные массивы переносятся с отступами."""
        long_row = [Decimal(f"{index}.5") for index in range(30)]
        data = {"matrix": [long_row, [Decimal("1.0")]]}
        text = dumps(data)
        assert "\n        0.5,\n" in text
        assert "\n    [1.0],\n" in text
        assert all(len(line) <= MAX_LINE_WIDTH
                   for line in text.splitlines())
        parsed = tomllib.loads(text)["matrix"]
        assert parsed == [[float(item) for item in long_row], [1.0]]

    def test_short_array_stays_inline(self):
        """Короткие массивы остаются в одной строке."""
        assert dumps({"a": [Decimal("1.0")] * 3}) == "a = [1.0, 1.0, 1.0]\n"
