.PHONY: test test-unit test-api test-cli test-integration test-watch lint format

# Run all tests
test: test-unit test-integration

# Run unit tests (colocated in src/)
test-unit:
	uv run pytest src/ -v --tb=short

# Run integration tests for API
test-api:
	uv run pytest tests/api/ -v --tb=short

# Run integration tests for CLI
test-cli:
	uv run pytest tests/cli/ -v --tb=short

# Run all integration tests
test-integration: test-api test-cli

# Watch mode for unit tests during development
test-watch:
	uv run ptw src/ -- -v --tb=short

# Watch mode for all tests
test-watch-all:
	uv run ptw src/ tests/ -- -v --tb=short

# Run tests with coverage
test-cov:
	uv run pytest src/ tests/ -v --cov=reddit_monitor --cov-report=term-missing

# Lint code
lint:
	uv run ruff check src/ tests/

# Format code
format:
	uv run ruff format src/ tests/

# Install development dependencies
dev:
	uv sync --dev

# Clean up
clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .pytest_cache -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
