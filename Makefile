.PHONY: setup test lint format format-check typecheck check eval verify dev

setup:
	uv sync

test:
	uv run pytest

lint:
	uv run ruff check src tests

format:
	uv run ruff format src tests

format-check:
	uv run ruff format --check src tests

typecheck:
	uv run pyright

check: format-check lint typecheck test

eval:
	uv run python -m northstar.evaluation.runner --replay --gate

verify: check
	@if [ -f src/northstar/evaluation/runner.py ]; then \
		uv run python -m northstar.evaluation.runner --replay --gate; \
	else \
		echo "[NOTE] Eval gate skipped: src/northstar/evaluation/runner.py not built yet (foundation stage)."; \
	fi

dev:
	uv run uvicorn northstar.api.app:app --reload --port 8000
