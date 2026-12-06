"""Тесты примеров конфигураций из каталога examples."""

import tomllib

import pytest

from confconv import translate

EXAMPLES = ["ml_training", "web_server", "greenhouse"]


@pytest.mark.parametrize("name", EXAMPLES)
def test_example_matches_expected(examples_dir, name):
    """Трансляция примера совпадает с сохранённым результатом."""
    source = (examples_dir / f"{name}.conf").read_text(encoding="utf-8")
    expected = (examples_dir / f"{name}.toml").read_text(encoding="utf-8")
    assert translate(source) == expected


@pytest.mark.parametrize("name", EXAMPLES)
def test_example_is_valid_toml(examples_dir, name):
    """Результат трансляции примера - корректный TOML."""
    source = (examples_dir / f"{name}.conf").read_text(encoding="utf-8")
    assert tomllib.loads(translate(source))


def test_ml_training_values(examples_dir):
    """Константы примера ML подставлены во вложенные массивы."""
    source = (examples_dir / "ml_training.conf").read_text(encoding="utf-8")
    data = tomllib.loads(translate(source))
    assert data["lr_schedule"][0] == [0.0, data["learning_rate"]]
    assert data["normalization"] == [data["mean"], data["std"]]
    assert data["experiment"][-2] == data["optimizer"]


def test_web_server_values(examples_dir):
    """Константы примера веб-сервера подставлены в маршруты."""
    source = (examples_dir / "web_server.conf").read_text(encoding="utf-8")
    data = tomllib.loads(translate(source))
    static_route, proxy_route, health_route = data["routes"]
    assert static_route[-1] == [data["document_root"], data["index_files"]]
    assert proxy_route[-1] == data["upstreams"]
    assert health_route[-1] == []
    assert data["error_log"] == "C:\\logs\\error.log"


def test_greenhouse_values(examples_dir):
    """Константы примера теплицы подставлены в описание датчиков."""
    source = (examples_dir / "greenhouse.conf").read_text(encoding="utf-8")
    data = tomllib.loads(translate(source))
    assert data["sensors"][0] == ["temperature", data["temperature_c"]]
    assert data["watering_schedule"] == [
        data["morning_watering"], data["evening_watering"],
    ]
    assert data["greenhouse_id"] == "GH-07 «Томаты»"
