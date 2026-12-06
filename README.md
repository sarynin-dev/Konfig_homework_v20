# confconv — транслятор учебного конфигурационного языка в TOML

Домашняя работа по дисциплине «Конфигурационное управление» (вариант 20).

## 1. Общее описание

`confconv` — инструмент командной строки на языке Python, преобразующий
текст на учебном конфигурационном языке (вариант 20) в формат TOML (v1.0.0).

Входной текст читается из файла, путь к которому задаётся ключом командной
строки (`-i` / `--input`). Результат в формате TOML записывается в файл,
путь к которому задаётся ключом `-o` / `--output`. При обнаружении
синтаксических или семантических ошибок транслятор выводит диагностическое
сообщение с указанием файла, номера строки, номера столбца и фрагмента
исходного текста в `stderr`, не создавая выходной файл.

Для синтаксического анализа используется специализированный инструмент
разбора [Lark](https://github.com/lark-parser/lark) (LALR(1)-парсер по
грамматике `src/confconv/grammar.lark`).

### Поддерживаемый синтаксис (вариант 20)

| Конструкция | Синтаксис | Пример |
| --- | --- | --- |
| Многострочный комментарий | `#\| ... \|#` | `#\| комментарий \|#` |
| Число | `[+-]?\d+\.\d+` | `3.14`, `-0.5`, `+10.25` |
| Строка | `@"..."` | `@"Это строка"` |
| Массив | `[ значение, значение, ... ]` | `[1.0, @"a", [2.0]]` |
| Имя | `[a-z][a-z0-9_]*` | `learning_rate`, `co2_ppm` |
| Объявление константы | `var имя значение;` | `var pi 3.14;` |
| Вычисление константы | `${имя}` | `${pi}` |

Особенности трансляции:

* объявления `var имя значение;` обрабатываются последовательно; ссылка
  `${имя}` подставляет значение ранее объявленной константы (в том числе
  внутри массивов любой глубины вложенности);
* ссылка на необъявленную константу и повторное объявление константы с тем
  же именем считаются семантическими ошибками;
* ключевое слово `var` зарезервировано и не может использоваться в качестве
  имени константы;
* каждая объявленная константа выводится как пара `ключ = значение` верхнего
  уровня документа TOML в порядке объявления;
* числа хранятся как `Decimal` и выводятся без потери точности и без
  недопустимых в TOML ведущих нулей (`007.50` -> `7.50`);
* длинные массивы автоматически форматируются с переносом элементов и
  отступами для удобочитаемости.

### Структура проекта

```text
.
├── src/confconv/
│   ├── grammar.lark     — грамматика учебного языка (Lark)
│   ├── nodes.py         — узлы абстрактного синтаксического дерева
│   ├── errors.py        — исключения и форматирование сообщений об ошибках
│   ├── parser.py        — LALR-парсер и построение AST
│   ├── evaluator.py     — вычисление констант на этапе трансляции
│   ├── toml_writer.py   — сериализация значений в формат TOML
│   ├── translator.py    — полный конвейер трансляции
│   ├── cli.py           — интерфейс командной строки
│   ├── __main__.py      — запуск через python -m confconv
│   └── __init__.py      — публичный API пакета
├── tests/               — модульные и интеграционные тесты (pytest)
├── examples/            — примеры конфигураций из разных предметных областей
├── run.sh               — скрипт запуска для Linux / macOS / Git Bash
├── run.bat              — скрипт запуска для Windows
├── Makefile             — цели сборки, тестирования и запуска
├── pyproject.toml       — метаданные пакета и настройки pytest
└── requirements.txt     — зависимости проекта
```

## 2. Описание всех функций и настроек

### Параметры командной строки

```text
confconv -i ПУТЬ -o ПУТЬ [-v] [-h]
```

| Ключ | Обязательность | Описание |
| --- | --- | --- |
| `-i ПУТЬ`, `--input ПУТЬ` | Да | Путь к входному файлу (UTF-8 / UTF-8 с BOM) |
| `-o ПУТЬ`, `--output ПУТЬ` | Да | Путь к выходному файлу TOML (каталоги создаются автоматически) |
| `-v`, `--version` | Нет | Показать версию инструмента и завершить работу |
| `-h`, `--help` | Нет | Показать справку по параметрам и завершить работу |

Коды возврата:

* `0` — успешная трансляция;
* `1` — синтаксическая или семантическая ошибка во входной конфигурации;
* `2` — ошибка аргументов командной строки или ошибка чтения/записи файла.

### Программный интерфейс (пакет `confconv`)

| Функция / класс | Модуль | Назначение |
| --- | --- | --- |
| `parse(text)` | `confconv.parser` | Разбирает входной текст с помощью Lark и возвращает список узлов `Declaration` |
| `evaluate(declarations)` | `confconv.evaluator` | Вычисляет константы `${имя}`, возвращает `имя -> значение` |
| `dumps(data)` | `confconv.toml_writer` | Сериализует словарь значений в текст TOML |
| `format_key(key)` | `confconv.toml_writer` | Форматирует ключ TOML (голый или в кавычках) |
| `format_pretty(value, offset, depth)` | `confconv.toml_writer` | Форматирует значение с переносом длинных массивов |
| `format_value(value)` | `confconv.toml_writer` | Форматирует значение в одну строку TOML |
| `format_number(value)` | `confconv.toml_writer` | Форматирует `Decimal` как число с плавающей точкой TOML |
| `format_string(value)` | `confconv.toml_writer` | Форматирует строку TOML с экранированием спецсимволов |
| `format_array(items)` | `confconv.toml_writer` | Форматирует однострочный массив TOML |
| `translate(text)` | `confconv.translator` | Выполняет полный цикл: `parse` -> `evaluate` -> `dumps` |
| `build_arg_parser()` | `confconv.cli` | Создаёт парсер аргументов `argparse` |
| `main(argv)` | `confconv.cli` | Точка входа CLI, возвращает код завершения процесса |
| `ConfigError` | `confconv.errors` | Базовое исключение (`message`, `line`, `column`, `render`) |
| `ConfigSyntaxError` | `confconv.errors` | Синтаксическая ошибка разбора |
| `ConfigSemanticError` | `confconv.errors` | Ошибка вычисления констант (неизвестная или повторная константа) |

## 3. Описание команд для сборки проекта и запуска тестов

Требуется Python 3.11 или выше (в тестах используется стандартный модуль
`tomllib`).

### Установка зависимостей и сборка пакета

Создание виртуального окружения и установка зависимостей:

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Установка пакета `confconv` (создаёт команду `confconv` в окружении):

```bash
pip install .
```

Либо с помощью прилагаемых скриптов:

```bash
# Linux / macOS / Git Bash:
./run.sh install

# Windows:
run.bat install

# Через Make:
make install
```

### Запуск тестов

```bash
# Напрямую через pytest:
pytest

# Через скрипты запуска:
./run.sh test
run.bat test
make test
```

Набор тестов (223 теста) покрывает все конструкции языка с учётом
вложенности, диагностику синтаксических и семантических ошибок,
сериализацию TOML, CLI и все примеры конфигураций.

## 4. Примеры использования

### Запуск из командной строки

```bash
# Через модуль Python:
PYTHONPATH=src python -m confconv -i examples/ml_training.conf -o ml.toml

# Через установленную команду (после pip install .):
confconv --input examples/web_server.conf --output web.toml

# Через скрипты запуска:
./run.sh -i examples/ml_training.conf -o ml.toml
run.bat -i examples\web_server.conf -o web.toml
make run ARGS='-i examples/greenhouse.conf -o greenhouse.toml'

# Трансляция всех примеров из каталога examples/:
./run.sh examples
run.bat examples
make examples
```

### Пример диагностики ошибки

При синтаксической ошибке (например, пропущена запятая в массиве):

```text
bad.conf:1:12: синтаксическая ошибка: неожиданный токен: число '2.0'; ожидалось: ']', ','
    var a [1.0 2.0];
               ^
```

### Пример 1. Машинное обучение (`examples/ml_training.conf`)

Входной файл:

```text
#|
  Пример 1. Предметная область: машинное обучение.
  Гиперпараметры обучения нейронной сети для классификации изображений.
|#

var model_name @"resnet18-cifar10";
var dataset_path @"/data/cifar10";

#| Базовые гиперпараметры |#
var learning_rate 0.001;
var weight_decay 0.0005;
var momentum 0.9;
var dropout 0.25;
var epochs 120.0;
var batch_size 128.0;

#| Нормализация входных изображений (по каналам R, G, B) |#
var mean [0.4914, 0.4822, 0.4465];
var std [0.2470, 0.2435, 0.2616];
var normalization [${mean}, ${std}];

var lr_schedule [
    [0.0, ${learning_rate}],
    [60.0, 0.0001],
    [90.0, 0.00001]
];

var augmentations [@"random_crop", @"horizontal_flip", @"cutout"];

var optimizer [
    @"sgd",
    ${learning_rate},
    ${momentum},
    ${weight_decay}
];

var experiment [
    ${model_name},
    ${dataset_path},
    ${epochs},
    ${batch_size},
    ${optimizer},
    ${augmentations}
];
```

Результат трансляции (`examples/ml_training.toml`):

```toml
model_name = "resnet18-cifar10"
dataset_path = "/data/cifar10"
learning_rate = 0.001
weight_decay = 0.0005
momentum = 0.9
dropout = 0.25
epochs = 120.0
batch_size = 128.0
mean = [0.4914, 0.4822, 0.4465]
std = [0.2470, 0.2435, 0.2616]
normalization = [[0.4914, 0.4822, 0.4465], [0.2470, 0.2435, 0.2616]]
lr_schedule = [[0.0, 0.001], [60.0, 0.0001], [90.0, 0.00001]]
augmentations = ["random_crop", "horizontal_flip", "cutout"]
optimizer = ["sgd", 0.001, 0.9, 0.0005]
experiment = [
    "resnet18-cifar10",
    "/data/cifar10",
    120.0,
    128.0,
    ["sgd", 0.001, 0.9, 0.0005],
    ["random_crop", "horizontal_flip", "cutout"],
]
```

### Пример 2. Веб-сервер (`examples/web_server.conf`)

Входной файл:

```text
#|
  Пример 2. Предметная область: веб-сервер.
  Настройки HTTP-сервера, обратного прокси и журналирования.
|#

var server_name @"example.org";
var listen_address @"0.0.0.0";
var http_version 1.1;

var read_timeout 30.0;
var write_timeout 30.0;
var keepalive_timeout 75.0;
var timeouts [${read_timeout}, ${write_timeout}, ${keepalive_timeout}];

var max_body_size_mb 16.0;
var rate_limit_rps 100.5;

var document_root @"/var/www/example.org/html";
var index_files [@"index.html", @"index.htm"];

var upstreams [
    [@"10.0.0.11:8080", 3.0],
    [@"10.0.0.12:8080", 1.0],
    [@"10.0.0.13:8080", 0.5]
];

var routes [
    [@"/", @"static", [${document_root}, ${index_files}]],
    [@"/api/", @"proxy", ${upstreams}],
    [@"/health", @"status", []]
];

var log_format @"$remote_addr - [$time_local] '$request' $status";
var access_log [@"/var/log/web/access.log", ${log_format}];
var error_log @"C:\logs\error.log";
```

Результат трансляции (`examples/web_server.toml`):

```toml
server_name = "example.org"
listen_address = "0.0.0.0"
http_version = 1.1
read_timeout = 30.0
write_timeout = 30.0
keepalive_timeout = 75.0
timeouts = [30.0, 30.0, 75.0]
max_body_size_mb = 16.0
rate_limit_rps = 100.5
document_root = "/var/www/example.org/html"
index_files = ["index.html", "index.htm"]
upstreams = [
    ["10.0.0.11:8080", 3.0],
    ["10.0.0.12:8080", 1.0],
    ["10.0.0.13:8080", 0.5],
]
routes = [
    [
        "/",
        "static",
        ["/var/www/example.org/html", ["index.html", "index.htm"]],
    ],
    [
        "/api/",
        "proxy",
        [
            ["10.0.0.11:8080", 3.0],
            ["10.0.0.12:8080", 1.0],
            ["10.0.0.13:8080", 0.5],
        ],
    ],
    ["/health", "status", []],
]
log_format = "$remote_addr - [$time_local] '$request' $status"
access_log = [
    "/var/log/web/access.log",
    "$remote_addr - [$time_local] '$request' $status",
]
error_log = "C:\\logs\\error.log"
```

### Пример 3. Умная теплица (`examples/greenhouse.conf`)

Дополнительный пример из предметной области автоматизации теплиц
(пороговые значения датчиков, расписание полива, коррекция температуры со
знаками `+` и `-`) находится в [examples/greenhouse.conf](examples/greenhouse.conf),
а результат его трансляции — в [examples/greenhouse.toml](examples/greenhouse.toml).
