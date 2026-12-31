"""run git read-only and record provenance: HEAD, branch, dirty, and why git could not say."""

from __future__ import annotations
import hashlib
import os
import subprocess

from probe.generated.units import BYTES_PER_MIB


def _read_only(env: dict | None = None) -> dict:
    """Git env for a capture: ``GIT_OPTIONAL_LOCKS=0`` so ``status`` never
    refreshes and rewrites the user's index behind their back. Every git call
    a capture makes goes through here; a capture never writes to ``.git``."""
    return {**(os.environ if env is None else env), "GIT_OPTIONAL_LOCKS": "0"}


def _git(
    cwd: str,
    *args: str,
    env: dict | None = None,
    check: bool = True,
    timeout: float | None = None,
) -> str:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=cwd,
            env=_read_only(env),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        if check:
            raise SnapshotError(f"git {' '.join(args)}: timed out after {timeout}s") from None
        return ""
    except OSError as exc:  # no git executable (a job image without it): a question git cannot answer
        if check:
            raise SnapshotError(f"git {' '.join(args)}: {exc}") from exc
        return ""
    if check and proc.returncode != 0:
        raise SnapshotError(f"git {' '.join(args)}: {proc.stderr.strip()}")
    return proc.stdout.strip()


def _repo_check(cwd: str, *, timeout: float | None = None) -> tuple[bool, str | None]:
    """``(inside a work tree, why git could not say)``. The reason is set only
    when git could not answer -- no git executable, or git refusing the repo
    (``detected dubious ownership`` in a container) -- never for a plain
    directory, which is not an error."""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=cwd,
            env=_read_only(),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return False, "timeout"
    except OSError as exc:  # no git binary (a slim image), or not executable
        return False, f"git is not runnable here ({type(exc).__name__})"
    if proc.returncode == 0 and proc.stdout.strip() == "true":
        return True, None
    stderr = proc.stderr.strip()
    if proc.returncode != 0 and "not a git repository" not in stderr:
        return False, (stderr.splitlines()[0] if stderr else f"git exited {proc.returncode}")
    return False, None


def is_git_repo(cwd: str) -> bool:
    """True inside a git work tree git can read. Any failure to ask -- no git
    executable, a repo git refuses -- is False, and the capture falls back to the
    directory manifest rather than to nothing."""
    return _repo_check(cwd)[0]


def _dot_git_above(cwd: str) -> bool:
    here = os.path.abspath(cwd)
    while True:
        if os.path.exists(os.path.join(here, ".git")):
            return True
        parent = os.path.dirname(here)
        if parent == here:
            return False
        here = parent


def is_same_as_head(cwd: str, path: str, sha256: str) -> bool:
    """Is ``path`` (relative to ``cwd``) committed at HEAD with exactly these bytes (``sha256``)? False when it is
    untracked, new, changed, or git cannot say. `.probeallow` pins only such a file: its hash is then one anyone
    with the repo can compute already (E10)."""
    try:
        process = subprocess.Popen(
            ["git", "cat-file", "blob", f"HEAD:./{path}"],
            cwd=cwd,
            env=_read_only(),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        return False
    digest = hashlib.sha256()
    with process:
        assert process.stdout is not None
        for chunk in iter(lambda: process.stdout.read(BYTES_PER_MIB), b""):
            digest.update(chunk)
    return process.returncode == 0 and digest.hexdigest() == sha256


def _common_dir(cwd: str) -> str | None:
    common = _git(cwd, "rev-parse", "--git-common-dir", check=False)
    if not common:
        return None
    return os.path.abspath(common if os.path.isabs(common) else os.path.join(cwd, common))
from probe.sdk.capture.code.code import SnapshotError  # noqa: E402 -- pieces need each other; the front door loads this one first
