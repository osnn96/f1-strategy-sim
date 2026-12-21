unexport PYTHONPATH

.PHONY: lint format typecheck test verify probe

lint:
	uv run ruff check .

format:
	uv run ruff format .

typecheck:
	uv run mypy src

test:
	uv run pytest -m "not live"

verify: lint typecheck test

probe:
	uv run python scripts/probe_sources.py
