#!/usr/bin/env sh
# Скрипт запуска транслятора confconv (Linux / macOS / Git Bash).
#
#   ./run.sh install                 - установить зависимости
#   ./run.sh test                    - запустить тесты
#   ./run.sh examples                - транслировать примеры из examples/
#   ./run.sh -i in.conf -o out.toml  - запустить транслятор
set -e

ROOT_DIR=$(cd "$(dirname "$0")" && pwd)

if [ -x "$ROOT_DIR/.venv/bin/python" ]; then
    PYTHON="$ROOT_DIR/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON=python3
else
    PYTHON=python
fi

PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONPATH

case "$1" in
    install)
        "$PYTHON" -m pip install -r "$ROOT_DIR/requirements.txt"
        ;;
    test)
        shift
        cd "$ROOT_DIR"
        "$PYTHON" -m pytest "$@"
        ;;
    examples)
        for source in "$ROOT_DIR"/examples/*.conf; do
            target="${source%.conf}.toml"
            "$PYTHON" -m confconv --input "$source" --output "$target"
            echo "$source -> $target"
        done
        ;;
    *)
        "$PYTHON" -m confconv "$@"
        ;;
esac
