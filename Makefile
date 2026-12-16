.DEFAULT_GOAL := help

UV ?= uv
RUN := $(UV) run --locked
EXAMPLE := example/zensical.toml
SERVE_ARGS ?=

.PHONY: help setup lint docs serve build browser test check clean

help:
	@printf '%s\n' \
	  'make setup    Install locked dependencies' \
	  'make serve    Serve the example locally (SERVE_ARGS for Zensical options)' \
	  'make docs     Strictly build the example into example/site/' \
	  'make build    Build the source distribution and wheel' \
	  'make browser  Install Chromium for the browser tests' \
	  'make check    Lint, build, install the wheel and test in Chromium' \
	  'make clean    Remove generated files'

setup:
	$(UV) sync --locked

lint:
	$(RUN) ruff check pearl_build.py tests ci src/pearl_preview
	$(RUN) ruff format --check pearl_build.py tests ci src/pearl_preview

docs:
	$(RUN) zensical build --clean --strict -f $(EXAMPLE)
	# Zensical copies non-template package files into the static output.
	rm -rf example/site/__pycache__ example/site/__init__.py example/site/mkdocs_theme.yml

serve:
	$(RUN) pearl-serve -f $(EXAMPLE) $(SERVE_ARGS)

build:
	$(UV) build --clear

browser:
	$(RUN) playwright install chromium

test: build
	$(RUN) python -m unittest discover -s ci -v
	$(RUN) python ci/release.py artifacts
	$(RUN) python -m unittest discover -s tests -v

check: lint docs test

clean:
	rm -rf .artifacts .ruff_cache dist example/.cache example/site
