#!/usr/bin/env bash
# Regenerates src/forge_dashboard/_generated from openapi/openapi.yaml.
#
# The spec first goes through hack/inline_refs.py: openapi-python-client can't
# follow a $ref that points inside a schema ("#/components/schemas/X/properties/y"),
# which forge-dashboard's BoardFacts is built from. It drops the schema and every
# response that uses it, logs "Unable to process schema ..." and still exits 0.
# The inlined copy lives in a temp dir, so openapi/openapi.yaml stays the pinned
# upstream file. If the generator still logs that warning, this script fails.
#
# SPEC, OUTPUT_DIR, PYTHON and GENERATOR override the defaults (tests use them).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

spec=${SPEC:-openapi/openapi.yaml}
output=${OUTPUT_DIR:-src/forge_dashboard/_generated}
read -ra python <<<"${PYTHON:-uv run python}"
read -ra generator <<<"${GENERATOR:-uv run openapi-python-client}"

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

"${python[@]}" hack/inline_refs.py "$spec" "$work/openapi.yaml"
"${generator[@]}" generate --path "$work/openapi.yaml" --meta none \
  --output-path "$output" --overwrite 2>&1 | tee "$work/generator.log"

if grep -q "Unable to process schema" "$work/generator.log"; then
  echo "generate.sh: the generator dropped a schema (see 'Unable to process schema' above)" >&2
  exit 1
fi
