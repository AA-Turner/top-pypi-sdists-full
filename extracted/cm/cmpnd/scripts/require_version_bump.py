"""Shipped source may not change while the version stays where it is.

The SDK releases when `[project] version` changes on main, and `release-sdk.yml`
skips publishing when that version already exists on PyPI — reporting success
either way. So a PR can change what the client sends, merge green, and publish
nothing: the released wheel keeps calling the old routes while the tree that
says otherwise sits on main. That is exactly how a client-breaking change went
out with no client to match it.

This closes it from the other side: if the shipped source here differs from what
the version named in pyproject.toml ALREADY published, the version is wrong and
must be bumped. Deliberately not a git diff against a merge base — the same
question is asked identically on a pull_request, a merge_group candidate and a
push to main, and it also catches the rarer, nastier case of a version being
re-pointed at a different tree than the one it published.

Shipped source is every file in the two published packages and nothing else
(see python-sdk/AGENTS.md, "Two packages, one published distribution"). That
includes package data such as the skill bundle's Markdown, because the wheel
carries it. Editing tests, docs or scripts does not oblige a release.

CI dependency: .github/workflows/ci-sdk.yml (`sdk-lint` job).
Runnable standalone:

    cd python-sdk && uv run python scripts/require_version_bump.py
"""

from __future__ import annotations

import hashlib
import io
import json
import sys
import tomllib
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable
from pathlib import Path

PYPI_URL = "https://pypi.org/pypi/cmpnd/{version}/json"

# The top-level packages the cmpnd wheel carries. Each is authored at the same
# path under python-sdk/ that it has inside the wheel.
SHIPPED_PACKAGES = ("cmpnd", "cmpnd_ingest")

FetchWheel = Callable[[str], bytes | None]

# Files a working tree holds that the wheel never carries: bytecode and the
# Finder's folder metadata.
_UNSHIPPED_SUFFIXES = (".pyc", ".pyo")
_UNSHIPPED_NAMES = frozenset({".DS_Store"})


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def tree_sources(root: Path) -> dict[str, str]:
    """Shipped files in the working tree, keyed by their installed path."""
    found: dict[str, str] = {}
    for package in SHIPPED_PACKAGES:
        base = root / package
        for path in sorted(base.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if path.name in _UNSHIPPED_NAMES or path.name.endswith(_UNSHIPPED_SUFFIXES):
                continue
            found[f"{package}/{path.relative_to(base).as_posix()}"] = digest(path.read_bytes())
    return found


def wheel_sources(blob: bytes) -> dict[str, str]:
    """Shipped files inside a published wheel, keyed the same way."""
    found: dict[str, str] = {}
    packages = tuple(f"{name}/" for name in SHIPPED_PACKAGES)
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        for name in archive.namelist():
            if not name.endswith("/") and name.startswith(packages):
                found[name] = digest(archive.read(name))
    return found


def declared_version(pyproject: Path) -> str:
    """The version `[project]` names."""
    with pyproject.open("rb") as handle:
        return tomllib.load(handle)["project"]["version"]


def fetch_wheel(version: str, url_template: str = PYPI_URL) -> bytes | None:
    """The published wheel for a version, or None when PyPI has no such version.

    None means "this version is new", which is the passing case — anything else
    (a network failure, a 5xx) raises, because a check that cannot see PyPI has
    not verified anything and must not report success.
    """
    try:
        with urllib.request.urlopen(url_template.format(version=version), timeout=30) as response:
            meta = json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise
    wheels = [f for f in meta["urls"] if f["filename"].endswith(".whl")]
    if not wheels:
        return None
    with urllib.request.urlopen(wheels[0]["url"], timeout=60) as response:
        return response.read()


def changed_files(tree: dict[str, str], published: dict[str, str]) -> list[str]:
    """Shipped files that differ between the working tree and the wheel."""
    return sorted(name for name in tree.keys() | published.keys() if tree.get(name) != published.get(name))


def report(version: str, changed: list[str]) -> str:
    shown = changed[:10]
    lines = [
        f"shipped source differs from what cmpnd {version} published, but the version has not moved:",
        "",
    ]
    lines += [f"  {name}" for name in shown]
    if len(changed) > len(shown):
        lines.append(f"  … and {len(changed) - len(shown)} more")
    lines += [
        "",
        "Bump [project] version in python-sdk/pyproject.toml (`uv version --bump patch`)",
        "and re-lock, so merging this actually publishes the client it describes.",
        "Otherwise release-sdk.yml runs green and publishes nothing, and the wheel",
        "users install stays behind the platform it is supposed to match.",
    ]
    return "\n".join(lines)


def check(root: Path, fetch: FetchWheel = fetch_wheel) -> tuple[int, str]:
    """Exit code and the line(s) to print."""
    version = declared_version(root / "pyproject.toml")
    blob = fetch(version)
    if blob is None:
        return 0, f"cmpnd {version} is not on PyPI yet — merging this publishes it"
    changed = changed_files(tree_sources(root), wheel_sources(blob))
    if changed:
        return 1, report(version, changed)
    return 0, f"shipped source is identical to published cmpnd {version} — no bump needed"


def main() -> int:
    code, message = check(Path(__file__).resolve().parents[1])
    print(message, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
