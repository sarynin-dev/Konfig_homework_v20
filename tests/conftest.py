"""Фикстуры pytest, общие для всех тестов."""

from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def write_file(tmp_path):
    """Фикстура: записать текст во временный файл и вернуть его путь."""
    def _write(name: str, text: str) -> str:
        """Создать файл ``name`` с содержимым ``text`` в UTF-8."""
        path = tmp_path / name
        path.write_text(text, encoding="utf-8")
        return str(path)
    return _write


@pytest.fixture
def examples_dir() -> Path:
    """Фикстура: каталог с примерами конфигураций."""
    return PROJECT_ROOT / "examples"
