.PHONY: install dev test coverage lint format typecheck security audit clean

install:
	pip install -e .

dev:
	pip install -e ".[dev]"

test:
	pytest tests/ -v --tb=short

coverage:
	pytest tests/ --tb=short -q --cov=src/mcp_radar --cov-report=term-missing --cov-fail-under=85

lint:
	ruff check src/ tests/

format:
	ruff format src/ tests/

typecheck:
	mypy src/mcp_radar/

security:
	bandit -r src/ -c pyproject.toml || true
	pip-audit || true

audit: lint typecheck security coverage

clean:
	rm -rf build/ dist/ *.egg-info .pytest_cache .mypy_cache .ruff_cache htmlcov/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

publish-test:
	python -m build
	twine upload --repository testpypi dist/*

publish:
	python -m build
	twine upload dist/*
