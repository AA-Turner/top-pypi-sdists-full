#!/usr/bin/env bash
# For each published package, print its current version, its last release tag, and
# the commits since that tag that touch files the package is built from. A package
# with no commits listed has nothing new to release.
#
# Usage: changed-packages.sh [--stat]
#   --stat  also print a diffstat of those changes for each package
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"

stat=false
[ "${1:-}" = "--stat" ] && stat=true

# Rust sources compiled into every native/wasm binding.
rust_core=(src packages Cargo.toml Cargo.lock .cargo rust-toolchain.toml)

# name | manifest holding the version | pathspecs the published artifact is built from
packages=(
	"@discord/markdown-types|lib/types/package.json|lib/types"
	"@discord/markdown-wasm|lib/wasm/package.json|lib/wasm ffi/wasm ${rust_core[*]} :!lib/wasm/**/*.test.js :!lib/wasm/**/*.bench.js"
	"@discord/markdown-react|lib/react/package.json|lib/react :!lib/react/test"
	"@discord/markdown-react-native|lib/react-native/package.json|lib/react-native ffi/jni ffi/c ${rust_core[*]} :!lib/react-native/example :!lib/react-native/**/*.test.js"
	"discord-markdown-py|ffi/py/pyproject.toml|ffi/py ${rust_core[*]}"
)

version_of() {
	case "$1" in
	*.json) jq -r .version "$1" ;;
	*.toml) sed -n 's/^version = "\(.*\)"/\1/p' "$1" | head -1 ;;
	esac
}

for entry in "${packages[@]}"; do
	IFS='|' read -r name manifest paths <<<"$entry"
	read -ra pathspecs <<<"$paths"

	version=$(version_of "$manifest")
	tag=$(git tag --list "$name@*" --sort=-v:refname | head -1)

	echo "== $name (manifest: $manifest, version: $version, last tag: ${tag:-none})"
	if [ -z "$tag" ]; then
		echo "   no release tag found; compare against npm/PyPI manually"
		echo
		continue
	fi
	if [ "$tag" != "$name@$version" ]; then
		echo "   NOTE: manifest version differs from last tag; a bump may already be in progress"
	fi

	log=$(git log --oneline "$tag..HEAD" -- "${pathspecs[@]}")
	if [ -z "$log" ]; then
		echo "   no changes since $tag"
	else
		sed 's/^/   /' <<<"$log"
		if $stat; then
			git diff --stat "$tag..HEAD" -- "${pathspecs[@]}" | sed 's/^/   /'
		fi
	fi
	echo
done
