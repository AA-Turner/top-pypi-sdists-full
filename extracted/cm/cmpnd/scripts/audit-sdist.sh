#!/usr/bin/env bash
# Report what a `cmpnd` release would actually publish, by building the artifacts
# and reading them — never by reading the build config.
#
# The distinction this exists to enforce: a release uploads a wheel *and an
# sdist*, and the two carry very different things. The wheel carries the two
# packages named in `[tool.hatch.build.targets.wheel]`. The sdist carries
# everything hatchling does not exclude, which is nearly the whole component —
# tests, scripts, docs, plan docs, agent instructions. So the sdist is **opt-out**:
# a directory added under `python-sdk/` is published by default, and nobody has to
# decide to publish it. That is the regression this catches, and reading
# `pyproject.toml` cannot catch it, because the interesting content is precisely
# what the config never mentions.
#
# Two different verdicts, deliberately:
#
#   - **Secret-shaped strings fail the run.** The published artifacts are clean of
#     these today and must stay clean. A credential in a release cannot be
#     withdrawn — the version is immutable once PyPI accepts it — so this is the
#     one thing worth a hard stop.
#   - **Internal ticket ids are reported, not failed.** Sdists already on PyPI
#     carry them in tests and plan docs, so failing here would fail on the state
#     of the tree rather than on a change to it. Whether to narrow the sdist,
#     stop writing ids under `python-sdk/`, or relax the rule is an open decision;
#     this script's job is to make the number visible instead of surprising.
#
# Usage:
#   python-sdk/scripts/audit-sdist.sh
set -euo pipefail

cd "$(dirname "$0")/.."

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

echo "==> building the artifacts a release would upload"
uv build --out-dir "$work/dist" >/dev/null 2>&1

sdist="$(find "$work/dist" -name '*.tar.gz' -print -quit)"
wheel="$(find "$work/dist" -name '*.whl' -print -quit)"
echo "    sdist: $(basename "$sdist")"
echo "    wheel: $(basename "$wheel")"

mkdir -p "$work/x"
tar xzf "$sdist" -C "$work/x"
root="$(find "$work/x" -mindepth 1 -maxdepth 1 -type d -print -quit)"

echo
echo "==> top level of the sdist (everything here is on PyPI)"
ls -A "$root" | sort | sed 's|^|    |'

echo
echo "==> secret-shaped strings (must be none)"
# Assembled from parts so this script does not itself match the patterns it greps
# for, which would make every run report a hit on the auditor.
secrets="(sk-[A-Za-z0-9_-]{16,}|AKIA[A-Z0-9]{12,}|gh""p_[A-Za-z0-9]{20,}|fw""_[A-Za-z0-9]{16,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
if hits="$(grep -rIEl "$secrets" "$root" 2>/dev/null)"; then
    echo "    FAIL — secret-shaped strings in files that would be published:"
    echo "$hits" | sed "s|$root|    |"
    echo
    echo "    A published version is immutable. Remove these before the release."
    exit 1
fi
echo "    none"

echo
echo "==> internal references (reported; see the open decision on narrowing the sdist)"
ticket_files="$(grep -rIlo 'CMP-[0-9]\+' "$root" 2>/dev/null | wc -l | tr -d ' ')"
echo "    files bearing internal ticket ids: $ticket_files"
if [ "$ticket_files" != "0" ]; then
    echo "    top paths:"
    grep -rIlo 'CMP-[0-9]\+' "$root" 2>/dev/null | sed "s|$root/||" | cut -d/ -f1-2 | sort | uniq -c | sort -rn | head -8 | sed 's|^|      |'
fi

echo
echo "==> what the wheel carries, for contrast"
python3 -c "
import sys, zipfile
names = zipfile.ZipFile(sys.argv[1]).namelist()
tops = sorted({n.split('/')[0] for n in names})
print('    ' + '\n    '.join(tops))
" "$wheel"
