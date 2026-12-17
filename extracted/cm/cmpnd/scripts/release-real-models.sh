#!/usr/bin/env bash
# CI dependency: .github/workflows/release-staging.yml and release-prod-real-models.yml.
#
# The real-model suite: tests that call real providers against a released stack.
# It blocks no merge. The release gate (release-gate.sh) runs test_trace_search.py,
# which calls no model, so this script leaves it out.
#
# Usage: release-real-models.sh [agent]
#
# With no argument it runs the suite. With `agent` it runs the tests marked `agent`,
# which drive a coding agent through the Cmpnd skill. They run in a job of their
# own, in parallel with the suite, because one agent session takes most of the
# suite job's time budget. They get no reruns: a rerun repeats the whole session.
set -euo pipefail

case "${1:-}" in
"")
	uv run --extra dev python -m pytest \
		tests/real_models/ \
		--ignore=tests/real_models/test_trace_search.py \
		-m "(forall_workers or worker_independent) and not agent" \
		-v -rs \
		--reruns 2 --reruns-delay 120 \
		--only-rerun "RetryableProviderError"
	;;
agent)
	PLATFORM_SKILL_AGENT=claude-code uv run --extra dev python -m pytest \
		tests/real_models/ \
		-m "agent" \
		-v -rs -s
	;;
*)
	echo "release-real-models.sh: unknown selection '$1'; usage: release-real-models.sh [agent]" >&2
	exit 2
	;;
esac
