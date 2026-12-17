#!/usr/bin/env bash
# CI dependency: .github/workflows/release-staging.yml and
# release-prod-real-models.yml, in the real-model jobs (release-*-real-models and
# release-*-real-models-agent).
#
# Mint a short-term Bedrock bearer token from the job's AWS credentials, mask it,
# and export it as PLATFORM_BEDROCK_KEY through $GITHUB_ENV.
#
# Usage: export-bedrock-token.sh [--optional]
#
# --verify probes bedrock:InvokeModel first. Without --optional, a failed mint
# fails the step: the agent test would otherwise skip, and a job whose only test
# skipped reports green having run nothing. With --optional, a failed mint exports
# nothing and the suite's provider tests skip.
set -euo pipefail

optional=""
case "${1:-}" in
"") ;;
--optional) optional=1 ;;
*)
	echo "export-bedrock-token.sh: unknown argument '$1'; usage: export-bedrock-token.sh [--optional]" >&2
	exit 2
	;;
esac

if token=$(uv run --quiet --with boto3 python tests/real_models/mint_bedrock_token.py --verify); then
	echo "::add-mask::$token"
	echo "PLATFORM_BEDROCK_KEY=$token" >>"$GITHUB_ENV"
	echo "Bedrock token minted; real-model tests will run on Bedrock."
elif [[ -n "$optional" ]]; then
	echo "Bedrock unavailable; real-model provider tests will skip."
else
	echo "export-bedrock-token.sh: could not mint a Bedrock token" >&2
	exit 1
fi
