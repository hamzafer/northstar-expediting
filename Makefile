.PHONY: setup test lint format typecheck check dev eval

setup:
	uv sync

test:
	uv run pytest

lint:
	uv run ruff check src tests

format:
	uv run ruff format src tests

typecheck:
	uv run pyright

check: lint typecheck test

dev:
	uv run uvicorn northstar.api.app:app --reload --port 8000

eval:
	uv run python -m northstar.evaluation.runner
