.PHONY: setup test lint-py format typecheck build build-check lint lint-online seeds render harness-score check

UV = uv run

setup:
	uv sync
	cd scripts && npm ci

test:
	$(UV) pytest -q

# ruff (lint + formatação) e mypy nos scripts Python e nos hooks
lint-py:
	$(UV) ruff check .
	$(UV) ruff format --check .

format:
	$(UV) ruff check --fix .
	$(UV) ruff format .

typecheck:
	$(UV) mypy

build:
	$(UV) python scripts/build.py

build-check:
	$(UV) python scripts/build.py --check

lint:
	$(UV) python scripts/lint.py

lint-online:
	$(UV) python scripts/lint.py --online

seeds:
	$(UV) python scripts/check_seeds.py

# make render D=docs/01-fundamentos/tokens/diagram.excalidraw
render:
	node scripts/render_diagram.mjs $(D)

# Maturidade do harness (https://github.com/paladini/harness-score)
harness-score:
	npx --yes harness-score

check: test lint-py typecheck build-check lint
