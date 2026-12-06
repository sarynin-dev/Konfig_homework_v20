"""Тесты вычисления констант на этапе трансляции."""

from decimal import Decimal

import pytest

from confconv import ConfigSemanticError, evaluate, parse
from helpers import position


def run(text: str) -> dict:
    """Разобрать и вычислить конфигурацию."""
    return evaluate(parse(text))


class TestEvaluation:
    """Корректные вычисления констант."""

    def test_literals(self):
        """Литералы вычисляются в Decimal, str и list."""
        result = run('var n -1.50; var s @"текст"; var a [1.0, @"x", []];')
        assert result == {
            "n": Decimal("-1.50"),
            "s": "текст",
            "a": [Decimal("1.0"), "x", []],
        }

    def test_order_is_preserved(self):
        """Порядок констант совпадает с порядком объявления."""
        result = run("var z 1.0; var a 2.0; var m 3.0;")
        assert list(result) == ["z", "a", "m"]

    def test_simple_ref(self):
        """${имя} подставляет значение константы."""
        assert run("var a 2.5; var b ${a};")["b"] == Decimal("2.5")

    def test_chain_of_refs(self):
        """Цепочка констант: c -> b -> a."""
        result = run('var a @"v"; var b ${a}; var c ${b};')
        assert result["c"] == "v"

    def test_ref_to_array(self):
        """Ссылка на массив подставляет весь массив."""
        result = run("var a [1.0, [2.0]]; var b ${a};")
        assert result["b"] == [Decimal("1.0"), [Decimal("2.0")]]

    def test_refs_in_nested_arrays(self):
        """Ссылки на любом уровне вложенности массивов."""
        text = (
            'var x 1.0;\nvar s @"s";\nvar inner [${x}, [${s}, ${x}]];\n'
            "var outer [${inner}, [[${inner}]], []];"
        )
        inner = [Decimal("1.0"), ["s", Decimal("1.0")]]
        assert run(text)["outer"] == [inner, [[inner]], []]

    def test_substituted_values_are_independent(self):
        """Подставленные массивы - независимые копии."""
        result = run("var a [1.0]; var b ${a};")
        result["b"].append(Decimal("2.0"))
        assert result["a"] == [Decimal("1.0")]

    def test_empty_config(self):
        """Пустая конфигурация даёт пустой словарь."""
        assert run("#| пусто |#") == {}


class TestEvaluationErrors:
    """Ошибки вычисления констант."""

    def test_undefined_constant(self):
        """Ссылка на необъявленную константу."""
        with pytest.raises(ConfigSemanticError) as info:
            run("var a 1.0;\nvar b [1.0, ${missing}];")
        assert "неизвестная константа 'missing'" in info.value.message
        assert position(info.value) == "2:15"

    def test_forward_reference(self):
        """Константу нельзя использовать до её объявления."""
        with pytest.raises(ConfigSemanticError) as info:
            run("var a ${b};\nvar b 1.0;")
        assert "'b'" in info.value.message
        assert position(info.value) == "1:9"

    def test_self_reference(self):
        """Константа не может ссылаться на саму себя."""
        with pytest.raises(ConfigSemanticError):
            run("var a [${a}];")

    def test_redefinition(self):
        """Повторное объявление константы запрещено."""
        with pytest.raises(ConfigSemanticError) as info:
            run("var a 1.0;\nvar b 2.0;\n  var a 3.0;")
        assert "уже объявлена (строка 1, столбец 5)" in info.value.message
        assert position(info.value) == "3:7"

    def test_error_in_deeply_nested_ref(self):
        """Ошибка в глубоко вложенной ссылке указывает на неё."""
        with pytest.raises(ConfigSemanticError) as info:
            run("var a [[[1.0, [${nope}]]]];")
        assert position(info.value) == "1:18"
