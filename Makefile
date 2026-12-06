PYTHON ?= python3
export PYTHONPATH := src

.PHONY: help install test examples run clean

help:
	@echo "make install   - установить зависимости"
	@echo "make test      - запустить тесты"
	@echo "make examples  - транслировать примеры из examples/"
	@echo "make run ARGS='-i in.conf -o out.toml' - запустить транслятор"
	@echo "make clean     - удалить временные файлы"

install:
	$(PYTHON) -m pip install -r requirements.txt

test:
	$(PYTHON) -m pytest

examples:
	for f in examples/*.conf; do \
		$(PYTHON) -m confconv --input "$$f" --output "$${f%.conf}.toml" \
			|| exit 1; \
		echo "$$f -> $${f%.conf}.toml"; \
	done

run:
	$(PYTHON) -m confconv $(ARGS)

clean:
	rm -rf .pytest_cache
	find . -name "__pycache__" -type d -prune -exec rm -rf {} +
