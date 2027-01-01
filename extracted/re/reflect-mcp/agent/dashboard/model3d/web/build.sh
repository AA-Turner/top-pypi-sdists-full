#!/usr/bin/env bash
# Rebuild the two bundles of the text-to-3D maker from web/*.src.js.
# The libraries (manifold-3d, Apache-2.0; three, MIT) are fetched into a
# temporary folder; nothing is installed in the repository.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
MOCK="$HERE/../../../design/mocks/model3d"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cp "$HERE/app.src.js" "$HERE/worker.src.js" "$TMP/"
cd "$TMP"
printf '{"type":"module","private":true}\n' > package.json
npm install --no-audit --no-fund --ignore-scripts --silent \
    manifold-3d@3.5.5 three@0.188.0 esbuild@0.25
ESBUILD=node_modules/esbuild/bin/esbuild
node node_modules/esbuild/install.js >/dev/null
$ESBUILD worker.src.js --bundle --minify --format=esm --platform=browser \
    --loader:.wasm=binary --external:node:* --legal-comments=none \
    --outfile="$HERE/../worker.bundle.js"
$ESBUILD app.src.js --bundle --minify --format=esm --platform=browser \
    --legal-comments=none --outfile="$MOCK/app.js"
