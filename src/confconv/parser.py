"""Синтаксический анализатор учебного конфигурационного языка.

Разбор выполняется LALR(1)-парсером библиотеки Lark по грамматике из
файла ``grammar.lark``. Дерево разбора преобразуется в узлы из
:mod:`confconv.nodes`, а исключения Lark - в :class:`ConfigSyntaxError`
с понятными сообщениями на русском языке.
"""

from decimal import Decimal
from functools import lru_cache

from lark import Lark, Token, Transformer, v_args
from lark.exceptions import UnexpectedCharacters, UnexpectedInput
from lark.exceptions import UnexpectedToken

from confconv.errors import ConfigSyntaxError
from confconv.nodes import ArrayLiteral, ConstRef, Declaration
from confconv.nodes import NumberLiteral, StringLiteral, Value

END_OF_INPUT = "$END"

STRING_PREFIX = '@"'
STRING_SUFFIX = '"'

TERMINAL_DESCRIPTIONS = {
    "_VAR": "ключевое слово 'var'",
    "NAME": "имя",
    "NUMBER": "число",
    "STRING": "строка",
    "_LBRACKET": "'['",
    "_RBRACKET": "']'",
    "_COMMA": "','",
    "_SEMICOLON": "';'",
    "_REF_OPEN": "'${'",
    "_REF_CLOSE": "'}'",
    END_OF_INPUT: "конец файла",
}

CHARACTER_HINTS = (
    ("#|", "незакрытый многострочный комментарий: ожидалось '|#'"),
    ("|#", "закрывающий '|#' без открывающего '#|'"),
    (STRING_PREFIX, "незакрытая строка: строка должна завершаться "
                    "символом '\"' в той же строке"),
    ("@", "некорректная строка: ожидалось @\"текст\""),
    ("$", "некорректное вычисление константы: ожидалось ${имя}"),
)

NUMBER_START = "+-0123456789."
NUMBER_HINT = "некорректное число: ожидался формат [+-]цифры.цифры, " \
              "например 3.14 или -0.5"
NAME_HINT = "некорректное имя: имя должно соответствовать " \
            "[a-z][a-z0-9_]*"


class _AstBuilder(Transformer):
    """Преобразователь дерева разбора Lark в узлы :mod:`confconv.nodes`."""

    def start(self, declarations: list[Declaration]) -> list[Declaration]:
        """Вернуть список объявлений конфигурации."""
        return list(declarations)

    @v_args(inline=True)
    def declaration(self, name: Token, value: Value) -> Declaration:
        """Построить объявление константы ``var имя значение;``."""
        return Declaration(str(name), value, name.line, name.column)

    @v_args(inline=True)
    def number(self, token: Token) -> NumberLiteral:
        """Построить числовой литерал."""
        return NumberLiteral(Decimal(str(token)))

    @v_args(inline=True)
    def string(self, token: Token) -> StringLiteral:
        """Построить строковый литерал, отбросив ``@"`` и ``"``."""
        text = str(token)
        return StringLiteral(text[len(STRING_PREFIX):-len(STRING_SUFFIX)])

    def array(self, items: list[Value]) -> ArrayLiteral:
        """Построить массив из (возможно, пустого) списка значений."""
        return ArrayLiteral(tuple(items))

    @v_args(inline=True)
    def const_ref(self, name: Token) -> ConstRef:
        """Построить узел вычисления константы ``${имя}``."""
        return ConstRef(str(name), name.line, name.column)


@lru_cache(maxsize=None)
def _get_parser() -> Lark:
    """Создать (один раз) и вернуть LALR-парсер языка."""
    return Lark.open(
        "grammar.lark",
        rel_to=__file__,
        parser="lalr",
        lexer="basic",
        start="start",
    )


def parse(text: str) -> list[Declaration]:
    """Разобрать текст конфигурации и вернуть список объявлений.

    Исключения:
        ConfigSyntaxError: текст не соответствует грамматике языка.
    """
    try:
        tree = _get_parser().parse(text)
    except UnexpectedCharacters as exc:
        raise _character_error(text, exc) from None
    except UnexpectedToken as exc:
        raise _token_error(text, exc) from None
    except UnexpectedInput as exc:
        raise ConfigSyntaxError(
            "некорректный ввод", exc.line, exc.column
        ) from None
    return _AstBuilder().transform(tree)


def _character_error(
    text: str, exc: UnexpectedCharacters
) -> ConfigSyntaxError:
    """Сформировать ошибку для символа, с которого не начинается токен."""
    rest = text[exc.pos_in_stream:]
    return ConfigSyntaxError(_character_hint(rest), exc.line, exc.column)


def _character_hint(rest: str) -> str:
    """Подобрать пояснение по началу нераспознанного фрагмента текста."""
    for prefix, hint in CHARACTER_HINTS:
        if rest.startswith(prefix):
            return hint
    char = rest[0]
    if char in NUMBER_START:
        return NUMBER_HINT
    if char.isalpha() or char == "_":
        return NAME_HINT
    return f"недопустимый символ {char!r}"


def _token_error(text: str, exc: UnexpectedToken) -> ConfigSyntaxError:
    """Сформировать ошибку для токена, недопустимого в данном месте."""
    token = exc.token
    expected = _describe_expected(_acceptable_terminals(exc))
    if token.type == END_OF_INPUT:
        line, column = _end_position(text)
        message = f"неожиданный конец файла; ожидалось: {expected}"
        return ConfigSyntaxError(message, line, column)
    message = f"неожиданный токен: {_describe_token(token)}; " \
              f"ожидалось: {expected}"
    return ConfigSyntaxError(message, token.line, token.column)


def _acceptable_terminals(exc: UnexpectedToken) -> set[str]:
    """Определить терминалы, действительно допустимые в месте ошибки.

    Множество ``exc.expected`` у LALR-парсера может быть шире из-за
    объединения состояний, поэтому допустимые терминалы уточняются
    моделированием разбора через интерактивный парсер Lark.
    """
    if exc.interactive_parser is None:
        return set(exc.expected)
    return set(exc.interactive_parser.accepts())


def _describe_token(token: Token) -> str:
    """Вернуть описание токена вместе с его текстом."""
    description = TERMINAL_DESCRIPTIONS.get(token.type, token.type)
    if token.type in ("NAME", "NUMBER", "STRING"):
        return f"{description} {str(token)!r}"
    return description


def _describe_expected(names: set[str]) -> str:
    """Перечислить ожидаемые токены в стабильном порядке."""
    order = list(TERMINAL_DESCRIPTIONS)
    known = sorted(
        (name for name in names if name in TERMINAL_DESCRIPTIONS),
        key=order.index,
    )
    return ", ".join(TERMINAL_DESCRIPTIONS[name] for name in known)


def _end_position(text: str) -> tuple[int, int]:
    """Вернуть строку и столбец позиции сразу за концом текста."""
    line = text.count("\n") + 1
    column = len(text) - text.rfind("\n")
    return line, column
