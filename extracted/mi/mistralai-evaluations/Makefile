.PHONY: lint format typecheck test test-mistralai-v2 install build clean publish

# Standard targets (per CLAUDE.md convention)

lint: format typecheck
	uv run ruff check .

format:
	uv run ruff format .
	uv run ruff check --fix .

typecheck:
	uv run mypy mistralai

# The SDK supports mistralai 3.x (locked, on httpx2) and 2.x (on httpx): test both.
test: test-mistralai-v2
	uv run pytest

test-mistralai-v2:
	uv run --with "mistralai>=2.7.1,<3" pytest

install:
	uv sync

# Build and publish targets

clean:
	rm -rf dist/

build: clean
	uv build

publish: build
	@if [ -z "$$GEMFURY_USERNAME" ] || [ -z "$$GEMFURY_PASSWORD" ]; then \
		echo "Error: GEMFURY_USERNAME and GEMFURY_PASSWORD must be set"; \
		exit 1; \
	fi
	uv publish --publish-url https://push.fury.io/mistralai/ --username $$GEMFURY_USERNAME --password $$GEMFURY_PASSWORD
