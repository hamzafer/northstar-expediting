.PHONY: setup test lint format typecheck eval verify dev

setup:
	uv sync

test:
	uv run pytest

lint:
	uv run ruff format --check src tests
	uv run ruff check src tests

format:
	uv run ruff format src tests

typecheck:
	uv run pyright

eval:
	uv run python -m northstar.evaluation.runner --replay --gate

verify: lint typecheck test

dev:
	uv run uvicorn northstar.api.app:app --reload --port 8000
