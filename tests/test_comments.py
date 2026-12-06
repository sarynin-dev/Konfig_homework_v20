"""Тесты многострочных комментариев #| ... |#."""

from decimal import Decimal

import pytest

from confconv import ConfigSyntaxError, parse
from confconv.nodes import ArrayLiteral, NumberLiteral
from confconv.nodes import StringLiteral
from helpers import parse_value, position


class TestComments:
    """Комментарии допускаются между любыми токенами."""

    @pytest.mark.parametrize("text", [
        "#| комментарий |# var x 1.0;",
        "var x 1.0; #| комментарий |#",
        "#|\nмногострочный\nкомментарий\n|#\nvar x 1.0;",
        "var #| a |# x #| b |# 1.0 #| c |# ;",
        "#||# var x 1.0;",
        "#|||# var x 1.0;",
        "#| # | |\n # |# var x 1.0;",
        "#| var y 2.0; |# var x 1.0;",
        "#| a |##| b |#var x 1.0;#| c |#",
        "#| @\"строка\" [1.0, |# var x 1.0;",
    ])
    def test_comment_is_ignored(self, text):
        """Комментарий в любом месте не влияет на результат."""
        result = [(item.name, item.value) for item in parse(text)]
        assert result == [("x", NumberLiteral(Decimal("1.0")))]

    def test_comments_inside_nested_arrays(self):
        """Комментарии внутри вложенных массивов."""
        value = parse_value(
            "[ #| первый |# 1.0, [ #|\n вложенный\n |# @\"a\" ] #| к |# ]"
        )
        assert value == ArrayLiteral((
            NumberLiteral(Decimal("1.0")),
            ArrayLiteral((StringLiteral("a"),)),
        ))

    def test_comment_inside_string_is_text(self):
        """Внутри строки #| ... |# - обычный текст."""
        assert parse_value('@"#| x |#"') == StringLiteral("#| x |#")

    def test_comments_do_not_nest(self):
        """Вложенные комментарии не поддерживаются: первый |# закрывает."""
        with pytest.raises(ConfigSyntaxError):
            parse("#| внешний #| внутренний |# хвост |# var x 1.0;")

    def test_unclosed_comment(self):
        """Незакрытый комментарий - ошибка в позиции его начала."""
        with pytest.raises(ConfigSyntaxError) as info:
            parse("var x 1.0;\n  #| не закрыт\nvar y 2.0;")
        assert "незакрытый многострочный комментарий" in info.value.message
        assert position(info.value) == "2:3"

    def test_stray_comment_end(self):
        """Закрывающий |# без открывающего."""
        with pytest.raises(ConfigSyntaxError) as info:
            parse("var x 1.0; |#")
        assert "без открывающего" in info.value.message

    @pytest.mark.parametrize("text", [
        "# однострочный\nvar x 1.0;",
        "// комментарий\nvar x 1.0;",
        "| # var x 1.0;",
        "#\n| var x 1.0; |#",
    ])
    def test_other_comment_styles_rejected(self, text):
        """Другие виды комментариев языком не поддерживаются."""
        with pytest.raises(ConfigSyntaxError):
            parse(text)
