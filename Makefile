.PHONY: setup test lint format format-check typecheck check eval verify dev serve serve-redis snapshot e2e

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

verify: check eval

dev:
	uv run uvicorn northstar.api.app:app --reload --port 8000

snapshot:
	uv run python -c "from northstar.review.demo import write_snapshot; write_snapshot()"

serve:
	scripts/serve.sh

serve-redis:
	scripts/serve.sh --redis

# Browser e2e (Playwright + local Chrome). BASE_URL=https://... runs it against a deployment.
e2e:
	uv run pytest -m e2e tests/e2e -p no:cacheprovider
