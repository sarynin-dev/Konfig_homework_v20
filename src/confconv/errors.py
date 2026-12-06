"""Исключения, возникающие при трансляции конфигурации."""


class ConfigError(Exception):
    """Базовая ошибка трансляции с привязкой к позиции во входном тексте.

    Атрибуты:
        message: человекочитаемое описание ошибки;
        line: номер строки (начиная с 1);
        column: номер столбца (начиная с 1).
    """

    kind = "ошибка"

    def __init__(self, message: str, line: int, column: int) -> None:
        """Сохранить описание ошибки и её позицию."""
        super().__init__(f"строка {line}, столбец {column}: {message}")
        self.message = message
        self.line = line
        self.column = column

    def render(self, source: str, text: str) -> str:
        """Сформировать подробное сообщение с фрагментом исходного текста.

        Аргументы:
            source: имя источника (обычно путь к входному файлу);
            text: полный входной текст, в котором найдена ошибка.

        Возвращает многострочное сообщение вида::

            файл:строка:столбец: вид ошибки: описание
                <строка исходного текста>
                <указатель ^ на позицию ошибки>
        """
        header = (
            f"{source}:{self.line}:{self.column}: "
            f"{self.kind}: {self.message}"
        )
        source_line = _line_at(text, self.line)
        if source_line is None:
            return header
        pointer = _pointer(source_line, self.column)
        return f"{header}\n    {source_line}\n    {pointer}"


class ConfigSyntaxError(ConfigError):
    """Синтаксическая ошибка: текст не соответствует грамматике языка."""

    kind = "синтаксическая ошибка"


class ConfigSemanticError(ConfigError):
    """Ошибка вычисления констант (неизвестная или повторная константа)."""

    kind = "семантическая ошибка"


def _line_at(text: str, line: int) -> str | None:
    """Вернуть строку текста с номером ``line`` или ``None``."""
    lines = text.split("\n")
    index = line - 1
    if index not in range(len(lines)):
        return None
    return lines[index].rstrip("\r")


def _pointer(source_line: str, column: int) -> str:
    """Построить строку с символом ``^`` под столбцом ``column``.

    Табуляции в префиксе сохраняются, чтобы указатель совпал с позицией
    при выводе в терминал.
    """
    prefix = source_line[:column - 1]
    padding = "".join(ch if ch == "\t" else " " for ch in prefix)
    return padding + "^"
