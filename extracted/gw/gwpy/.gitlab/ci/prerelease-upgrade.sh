#!/usr/bin/env bash
#
# Upgrade the direct dependencies of this project to their latest
# (pre-)releases, keeping all other (transitive) dependencies at the
# versions already installed.
#
# This is designed to be run after installing the project with only
# stable releases, so that pre-releases of packages that we don't depend
# on directly (whose compatibility isn't our concern) can't break things.
#
# A direct dependency whose pre-release requires a pre-release (or newer
# release) of a transitive dependency can't be upgraded, as those are
# held at the installed versions; these are reported with a warning
# (the upgrade doesn't fail).
#
# Usage: prerelease-upgrade.sh <dependency-group>
#
# This must be run from the project root, in the (activated) virtual
# environment in which the project is installed.
#

set -euo pipefail

group="${1:?usage: $0 <dependency-group>}"

workdir="$(mktemp -d)"
trap 'rm -rf "${workdir}"' EXIT

# normalise package names (PEP 503) so that they can be compared
normalise() {
    tr '[:upper:]' '[:lower:]' | sed -E 's/[-_.]+/-/g'
}

# names of the direct dependencies (of the project and the group)
uv pip compile --quiet --no-deps --no-header --no-annotate \
    pyproject.toml --group "${group}" \
    | sed -E 's/[=<>!~;[ @].*//' | normalise | sort -u \
    > "${workdir}/direct.txt"

# pin everything else at the installed versions
# (the project itself is installed from a path, so has no '==' line)
uv pip freeze | grep '==' > "${workdir}/installed.txt"
awk -F'==' '
    NR == FNR { direct[$0]; next }
    { name = tolower($1); gsub(/[-_.]+/, "-", name) }
    !(name in direct) { print }
' "${workdir}/direct.txt" "${workdir}/installed.txt" > "${workdir}/pinned.txt"

echo "Upgrading $(wc -l < "${workdir}/direct.txt") direct dependencies," \
     "with $(wc -l < "${workdir}/pinned.txt") other packages pinned"
uv pip install . \
    --group "${group}" \
    --upgrade \
    --prerelease allow \
    --constraint "${workdir}/pinned.txt"

# report direct dependencies that couldn't be upgraded because of the
# pins, by comparing with an unpinned resolution
uv pip compile --quiet --no-header --no-annotate --prerelease allow \
    pyproject.toml --group "${group}" \
    > "${workdir}/unpinned.txt"
uv pip freeze | grep '==' > "${workdir}/installed.txt"
skipped="$(awk -F'==' '
    FILENAME == ARGV[1] { direct[$0]; next }
    { name = tolower($1); gsub(/[-_.]+/, "-", name) }
    FILENAME == ARGV[2] { installed[name] = $2; next }
    (name in direct) && (name in installed) && installed[name] != $2 {
        printf "  %s %s (installed: %s)\n", $1, $2, installed[name]
    }
' "${workdir}/direct.txt" "${workdir}/installed.txt" "${workdir}/unpinned.txt")"

if [ -n "${skipped}" ]; then
    printf '\033[93mWARNING: the following pre-releases were not tested, as they\n' >&2
    printf 'require pre-releases (or newer releases) of other dependencies:\n' >&2
    printf '%s\033[0m\n' "${skipped}" >&2
fi
