"""Build the artifacts the release would upload, and validate them as the publisher does.

Until this ran on every PR, the first execution of the build+validate path was
the release itself — so a build backend that stamps metadata the publisher
rejects surfaced as a failed upload of a version already merged and announced.
That is not a place to discover the pairing is broken.

Two properties are worth stating, because both decide what a failure here means:

- `uv build` builds the sdist first and then the wheel FROM that sdist, so a
  file missing from the sdist fails here rather than shipping a wheel nobody
  can rebuild from source.
- `twine check --strict` promotes warnings to failures, which is what makes
  this a gate rather than a log line. It reads the same metadata the publisher
  reads, so it is the closest local answer to "would the upload be accepted".

What it does NOT prove is the transport: no upload, no index credentials, no
network. A green run says the artifact is well-formed and its metadata is
readable by the publisher's twine — not that PyPI is reachable or that the
token works.

The release builds a stamped checkout, so this does too. It writes a rehearsal
version and this commit into `pyproject.toml` with the release's own stamp
(`sdk_version.py stamp`), builds, and restores the file whatever happens. The
committed `0.0.0+source` never reaches the builder here or in the release.

Artifacts go to a scratch directory rather than `python-sdk/dist/`, so a stale
wheel from an earlier local build cannot be picked up by the glob and reported
as passing. CI's checkout is fresh; a developer's tree is not, and the check is
only worth having if both ask the same question.

CI dependency: .github/workflows/ci-sdk.yml (`sdk-lint` job).
Runnable standalone:

    cd python-sdk && uv run python scripts/check_release_artifacts.py
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

SDK_ROOT = Path(__file__).resolve().parent.parent

#: The version the rehearsal stamps. No upload ever carries it.
REHEARSAL_VERSION = "0.0.1"

#: Package data the CLI reads at run time, as source folders inside `cmpnd/`.
#: hatchling carries every file git does not ignore, so a gap here means an
#: ignore rule or a build setting dropped a file users need.
PACKAGE_DATA = ("skill_bundle", "cli/skill/_vendor")
_SKIPPED = ("__pycache__", ".DS_Store")


def missing_package_data(wheel: Path, root: Path = SDK_ROOT) -> list[str]:
    """Package-data files in the source tree that the built wheel lacks."""
    with zipfile.ZipFile(wheel) as archive:
        shipped = set(archive.namelist())
    missing: list[str] = []
    for folder in PACKAGE_DATA:
        for path in sorted((root / "cmpnd" / folder).rglob("*")):
            if not path.is_file() or any(part in _SKIPPED for part in path.parts) or path.suffix == ".pyc":
                continue
            name = path.relative_to(root).as_posix()
            if name not in shipped:
                missing.append(name)
    return missing


def _run(argv: list[str]) -> int:
    print(f"+ {' '.join(argv)}", flush=True)
    return subprocess.call(argv, cwd=SDK_ROOT)


def main() -> int:
    # A sibling script. Python puts this directory first on sys.path when it runs a
    # script, and the tests load this module without running main.
    import sdk_version

    pyproject = SDK_ROOT / "pyproject.toml"
    committed = pyproject.read_text()
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=SDK_ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()
    pyproject.write_text(sdk_version.stamp(committed, REHEARSAL_VERSION, commit))
    try:
        return _build_and_check()
    finally:
        pyproject.write_text(committed)


def _build_and_check() -> int:
    with tempfile.TemporaryDirectory(prefix="cmpnd-release-artifacts-") as out:
        if code := _run(["uv", "build", "--out-dir", out]):
            print("FAIL: the release artifacts do not build.", file=sys.stderr)
            return code

        # Match the two distribution formats by name rather than taking whatever
        # is in the directory: `uv build` also writes a `.gitignore` there, and
        # twine treats any file it is handed as a distribution and errors on it.
        # Sorted so a failure names the same file on every run and platform;
        # directory order is the filesystem's, which makes one unreproducible.
        artifacts = sorted(str(p) for p in Path(out).iterdir() if p.name.endswith((".whl", ".tar.gz")))
        if len(artifacts) != 2:
            print(
                f"FAIL: expected an sdist and a wheel in {out}, found: {artifacts or 'nothing'}.",
                file=sys.stderr,
            )
            return 1

        wheel = next(Path(a) for a in artifacts if a.endswith(".whl"))
        if wheel.name != f"cmpnd-{REHEARSAL_VERSION}-py3-none-any.whl":
            print(f"FAIL: the build ignored the stamped version and wrote {wheel.name}.", file=sys.stderr)
            return 1
        if missing := missing_package_data(wheel):
            print("FAIL: the wheel lacks package data the CLI reads:", file=sys.stderr)
            for name in missing:
                print(f"  {name}", file=sys.stderr)
            return 1

        # --no-sync: a sync would re-lock the stamped pyproject.toml and write the
        # rehearsal version into uv.lock.
        if code := _run(["uv", "run", "--no-sync", "twine", "check", "--strict", *artifacts]):
            print(
                "FAIL: the built artifacts would be rejected by the publisher.\n"
                "The build backend and the twine inside pypa/gh-action-pypi-publish "
                "move together — see the [build-system] comment in pyproject.toml.",
                file=sys.stderr,
            )
            return code

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
