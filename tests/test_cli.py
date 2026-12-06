"""Тесты интерфейса командной строки."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from confconv import __version__
from confconv.cli import EXIT_CONFIG_ERROR, EXIT_OK, EXIT_USAGE_ERROR
from confconv.cli import main

SRC_DIR = Path(__file__).resolve().parent.parent / "src"


def test_success(write_file, tmp_path):
    """Корректный вход записывается в выходной файл TOML."""
    source = write_file("in.conf", 'var a 1.5; var b [${a}, @"x"];')
    target = tmp_path / "out.toml"
    assert main(["--input", source, "--output", str(target)]) == EXIT_OK
    expected = 'a = 1.5\nb = [1.5, "x"]\n'
    assert target.read_text(encoding="utf-8") == expected


def test_short_options_and_nested_output_dir(write_file, tmp_path):
    """Короткие ключи; каталоги для выходного файла создаются."""
    source = write_file("in.conf", "var a 1.0;")
    target = tmp_path / "a" / "b" / "out.toml"
    assert main(["-i", source, "-o", str(target)]) == EXIT_OK
    assert target.read_text(encoding="utf-8") == "a = 1.0\n"


def test_bom_in_input(tmp_path):
    """Входной файл в UTF-8 с BOM читается корректно."""
    source = tmp_path / "bom.conf"
    source.write_bytes("var a 1.0;".encode("utf-8-sig"))
    target = tmp_path / "out.toml"
    assert main(["-i", str(source), "-o", str(target)]) == EXIT_OK


def test_syntax_error(write_file, tmp_path, capsys):
    """Синтаксическая ошибка: сообщение в stderr, файл не создаётся."""
    source = write_file("bad.conf", "var a 1.0;\nvar b [1.0 2.0];\n")
    target = tmp_path / "out.toml"
    code = main(["-i", source, "-o", str(target)])
    assert code == EXIT_CONFIG_ERROR
    assert not target.exists()
    err = capsys.readouterr().err
    assert f"{source}:2:12: синтаксическая ошибка:" in err
    assert "    var b [1.0 2.0];\n" in err
    assert "               ^" in err


def test_semantic_error(write_file, tmp_path, capsys):
    """Семантическая ошибка выводится с позицией."""
    source = write_file("bad.conf", "var a ${b};")
    code = main(["-i", source, "-o", str(tmp_path / "out.toml")])
    assert code == EXIT_CONFIG_ERROR
    assert f"{source}:1:9: семантическая ошибка:" in capsys.readouterr().err


def test_missing_input(tmp_path, capsys):
    """Отсутствующий входной файл - ошибка ввода-вывода."""
    missing = str(tmp_path / "nope.conf")
    code = main(["-i", missing, "-o", str(tmp_path / "out.toml")])
    assert code == EXIT_USAGE_ERROR
    assert "не удалось прочитать файл" in capsys.readouterr().err


def test_invalid_encoding(tmp_path, capsys):
    """Файл не в UTF-8 - ошибка ввода-вывода."""
    source = tmp_path / "cp1251.conf"
    source.write_bytes('var a @"привет";'.encode("cp1251"))
    code = main(["-i", str(source), "-o", str(tmp_path / "out.toml")])
    assert code == EXIT_USAGE_ERROR
    assert "не удалось прочитать файл" in capsys.readouterr().err


def test_output_is_directory(write_file, tmp_path, capsys):
    """Невозможность записи выходного файла - ошибка ввода-вывода."""
    source = write_file("in.conf", "var a 1.0;")
    code = main(["-i", source, "-o", str(tmp_path)])
    assert code == EXIT_USAGE_ERROR
    assert "не удалось записать файл" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [
    [], ["-i", "in.conf"], ["-o", "out.toml"], ["--unknown"],
])
def test_bad_arguments(argv):
    """Без обязательных ключей argparse завершает работу с кодом 2."""
    with pytest.raises(SystemExit) as info:
        main(argv)
    assert info.value.code == EXIT_USAGE_ERROR


def test_version(capsys):
    """Ключ --version выводит версию."""
    with pytest.raises(SystemExit) as info:
        main(["--version"])
    assert info.value.code == EXIT_OK
    assert __version__ in capsys.readouterr().out


def test_module_entry_point(write_file, tmp_path):
    """Запуск как модуля: python -m confconv."""
    source = write_file("in.conf", 'var s @"ok";')
    target = tmp_path / "out.toml"
    completed = subprocess.run(
        [sys.executable, "-m", "confconv", "-i", source, "-o", str(target)],
        env={**os.environ, "PYTHONPATH": str(SRC_DIR)},
        capture_output=True,
        check=False,
    )
    assert completed.returncode == EXIT_OK
    assert target.read_text(encoding="utf-8") == 's = "ok"\n'
