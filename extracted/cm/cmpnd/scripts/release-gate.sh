#!/usr/bin/env bash
# CI dependency: .github/workflows/release-staging.yml and release-prod-real-models.yml.
#
# The release gate that calls no model: it ingests one trace into the
# just-released stack and searches for it. A provider outage cannot fail it, so
# it can block a merge.
set -euo pipefail

uv run --extra dev python -m pytest \
  tests/real_models/test_trace_search.py \
  -v -rs
