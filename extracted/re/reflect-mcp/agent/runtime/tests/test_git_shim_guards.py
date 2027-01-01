# @scry.entry
# id: code.test-git-shim-guards~b4f71a9c
# kind: code
# status: active
# weight: 0.9
# tags: ["topic:git", "git", "scope:runtime", "runtime",
#        "topic:security", "security", "topic:tests", "tests",
#        "git-shim", "fork-bomb", "REFLECT_REAL_GIT", "recursion-guard",
#        "REFLECT_GIT_SHIM_DEPTH", "incident-2026-12-13", "wake-py",
#        "dispatch-singleton", "tick-timeout"]
# summary: >
#   Tests for the two git shim guards and dispatch singleton lock introduced
#   after the 2026-12-13 fork bomb incident (load ~460, 44 dispatcher pileup).
#   Covers: (1) agent/bin/git when REFLECT_REAL_GIT points at a shim (guard
#   finds real git instead), (2) agent/bin/git recursion backstop
#   (REFLECT_GIT_SHIM_DEPTH >= 1 → exit 126), (3) wire_git_shim()'s PATH walk
#   (git_author.is_git_shim) skips shim dirs and finds real git, (4) dispatch singleton
#   lock — second reflect-dispatch exits immediately when first holds lock.
#   Also: test_git_shim_guards, fork-bomb prevention, PATH shim, dispatch lock.
# rationale: >
#   Without these tests the two guards (dd1979b5c / 6b2e8c3e3 / this wake's
#   recursion backstop) have no regression coverage. The incident was severe
#   enough (box load 460, dashboard down) that test coverage is mandatory.
# applies: >
#   changing agent/bin/git, changing wake.py git shim recording, changing
#   dispatch.py singleton lock, debugging another fork-bomb recurrence
# seeded_questions:
#   - "Tests for git shim fork bomb prevention?"
#   - "REFLECT_REAL_GIT pointing at shim test"
#   - "REFLECT_GIT_SHIM_DEPTH test"
#   - "dispatch singleton lock test"
#   - "wake.py PATH shim skip test"
# @scry.entry.end
"""Tests for git shim fork bomb guards and dispatch singleton lock.

Incident 2026-12-13: REFLECT_REAL_GIT pointed at agent/bin/git (a shim),
causing ~400 recursive git calls and load average 460 on 8 cores.

Guards under test:
  1. agent/bin/git: when REFLECT_REAL_GIT is a shim, falls back to real git.
  2. agent/bin/git: REFLECT_GIT_SHIM_DEPTH >= 1 → immediate exit(126).
  3. wire_git_shim(): the PATH walk skips dirs holding a shim.
  4. dispatch.py: singleton lock — second dispatch exits when first holds lock.
"""
from __future__ import annotations

import fcntl
import os
import stat
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import pytest

from agent.lib.git_author import wire_git_shim

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

CHECKOUT_ROOT = Path(__file__).resolve().parents[3]
GIT_SHIM = CHECKOUT_ROOT / "agent" / "bin" / "git"
_REAL_GIT = "/usr/bin/git"


def _run_shim(env: dict, cwd: Path) -> subprocess.CompletedProcess:
    """Run `agent/bin/git --version` with cwd under pytest's tmp directory.

    The shim treats its current directory as the repository: it asks git
    for the git directory there and installs its commit-msg hook under
    the answer. Run from the checkout, that wrote into the checkout: with
    a stub git that prints the same text for every command, the answer
    was a made-up relative path, and the shim created
    <checkout>/real-git-called/hooks/commit-msg.
    """
    return subprocess.run(
        [sys.executable, str(GIT_SHIM), "--version"],
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
        cwd=str(cwd),
    )


def _make_fake_shim(tmp_dir: Path, name: str = "git") -> Path:
    """Write a fake git shim with the reflect-shim marker in the first 256 bytes."""
    p = tmp_dir / name
    p.write_text(
        "#!/usr/bin/env python3\n"
        "# reflect git shim — test fixture\n"
        "import sys\n"
        "sys.exit(1)\n"
    )
    p.chmod(0o755)
    return p


def _make_real_git_stub(tmp_dir: Path) -> Path:
    """Write a stub that behaves like git (exit 0, prints 'stub-git')."""
    p = tmp_dir / "git"
    p.write_text(
        "#!/bin/sh\n"
        'echo "stub-git $@"\n'
        "exit 0\n"
    )
    p.chmod(0o755)
    return p


# ---------------------------------------------------------------------------
# 1. agent/bin/git: REFLECT_REAL_GIT pointing at a shim → find real git
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not GIT_SHIM.exists(), reason="git shim not found")
def test_shim_ignores_shim_as_real_git(tmp_path):
    """When REFLECT_REAL_GIT is a shim, the shim falls back to searching PATH
    and finds the actual git binary — it must NOT recurse into the shim."""
    # Build a fake shim to serve as REFLECT_REAL_GIT
    fake_shim = _make_fake_shim(tmp_path, "fake-shim-git")

    # Build a stub real git that exits 0 so we can verify it was called
    stub_real = tmp_path / "real-git-stub"
    stub_real.write_text(
        "#!/bin/sh\n"
        "echo 'real-git-called'\n"
        "exit 0\n"
    )
    stub_real.chmod(0o755)

    # Place stub real git somewhere in PATH (a clean dir with no shim)
    real_git_dir = tmp_path / "real_bin"
    real_git_dir.mkdir()
    real_git = real_git_dir / "git"
    real_git.write_text(
        "#!/bin/sh\n"
        "echo 'real-git-called'\n"
        "exit 0\n"
    )
    real_git.chmod(0o755)

    env = os.environ.copy()
    env["REFLECT_REAL_GIT"] = str(fake_shim)   # points at a shim → must be ignored
    env["PATH"] = f"{real_git_dir}:{env.get('PATH', '/usr/bin:/bin')}"
    # Clear depth counter so we don't trigger the backstop
    env.pop("REFLECT_GIT_SHIM_DEPTH", None)
    env["REFLECT_GLOBAL_ENV_PATH"] = str(tmp_path / "nonexistent.env")

    stray = CHECKOUT_ROOT / "real-git-called"
    stray_before = stray.exists()

    result = _run_shim(env, tmp_path)
    # Should have called stub real git, not recursed
    assert "real-git-called" in result.stdout, (
        f"Expected 'real-git-called' in stdout but got:\n{result.stdout}\n"
        f"stderr: {result.stderr}"
    )
    # The stub answers `rev-parse --git-dir` with "real-git-called", so the
    # shim installs its hook under that name in its current directory. That
    # directory must be the tmp one, never the checkout.
    assert (tmp_path / "real-git-called" / "hooks" / "commit-msg").is_file()
    assert stray.exists() == stray_before, (
        f"the shim run created {stray} in the checkout"
    )


# ---------------------------------------------------------------------------
# 2. agent/bin/git: REFLECT_GIT_SHIM_DEPTH >= 1 → exit 126
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not GIT_SHIM.exists(), reason="git shim not found")
def test_shim_recursion_backstop(tmp_path):
    """When REFLECT_GIT_SHIM_DEPTH is already set (the shim was entered once),
    re-entry exits immediately with code 126 and a message on stderr.
    This prevents the fork-bomb failure mode."""
    env = os.environ.copy()
    env["REFLECT_GIT_SHIM_DEPTH"] = "1"
    env["REFLECT_REAL_GIT"] = _REAL_GIT
    env.pop("REFLECT_GIT_SHIM_DEPTH", None)  # remove first to re-add
    env["REFLECT_GIT_SHIM_DEPTH"] = "1"
    env["REFLECT_GLOBAL_ENV_PATH"] = str(tmp_path / "nonexistent.env")

    result = _run_shim(env, tmp_path)
    assert result.returncode == 126, (
        f"Expected exit code 126 (backstop), got {result.returncode}\n"
        f"stdout: {result.stdout}\nstderr: {result.stderr}"
    )
    assert "recursive" in result.stderr.lower() or "REFLECT_GIT_SHIM_DEPTH" in result.stderr, (
        f"Expected recursion error message in stderr, got: {result.stderr!r}"
    )


@pytest.mark.skipif(not GIT_SHIM.exists(), reason="git shim not found")
def test_shim_depth_not_set_executes_normally(tmp_path):
    """When REFLECT_GIT_SHIM_DEPTH is absent (normal first entry), the shim
    runs normally (exits with git's exit code, not 126)."""
    env = os.environ.copy()
    env.pop("REFLECT_GIT_SHIM_DEPTH", None)
    env["REFLECT_REAL_GIT"] = _REAL_GIT
    env["REFLECT_GLOBAL_ENV_PATH"] = str(tmp_path / "nonexistent.env")

    result = _run_shim(env, tmp_path)
    assert result.returncode != 126, (
        f"Shim should not backstop on first entry (depth=0). Got rc={result.returncode}"
    )
    # git --version should produce output containing "git"
    combined = result.stdout + result.stderr
    assert "git" in combined.lower(), (
        f"Expected 'git' in output but got:\n{combined}"
    )


# ---------------------------------------------------------------------------
# 3. wire_git_shim (called by wake.py): PATH-walking skips shim dirs
# ---------------------------------------------------------------------------

def test_wake_path_walking_skips_shim_dir(tmp_path):
    """Reproduce the incident environment: PATH starts with a dir holding a shim.
    The _is_git_shim() logic (now in wake.py) must skip that dir and find the
    real git further down PATH."""
    # Create a dir with a shim named 'git'
    shim_dir = tmp_path / "shim_bin"
    shim_dir.mkdir()
    shim_git = shim_dir / "git"
    shim_git.write_text(
        "#!/usr/bin/env python3\n"
        "# reflect git shim — test fixture\n"
    )
    shim_git.chmod(0o755)

    # Create a dir with a real-looking git
    real_dir = tmp_path / "real_bin"
    real_dir.mkdir()
    real_git = real_dir / "git"
    real_git.write_text("#!/bin/sh\nexit 0\n")
    real_git.chmod(0o755)

    env = {"PATH": os.pathsep.join([str(shim_dir), str(real_dir), "/usr/bin", "/bin"])}
    wire_git_shim(env)

    assert env["REFLECT_REAL_GIT"] == str(real_git)


def test_wake_path_walking_replaces_a_recorded_shim(tmp_path):
    """REFLECT_REAL_GIT already pointing at a shim is overwritten with the
    real git found on PATH."""
    shim_dir = tmp_path / "shim_bin"
    shim_dir.mkdir()
    shim_git = _make_fake_shim(shim_dir)
    real_dir = tmp_path / "real_bin"
    real_dir.mkdir()
    real_git = _make_real_git_stub(real_dir)

    env = {"REFLECT_REAL_GIT": str(shim_git),
           "PATH": os.pathsep.join([str(shim_dir), str(real_dir), "/usr/bin"])}
    wire_git_shim(env)

    assert env["REFLECT_REAL_GIT"] == str(real_git)


# ---------------------------------------------------------------------------
# 4. dispatch.py: singleton lock
# ---------------------------------------------------------------------------

def test_dispatch_singleton_lock(tmp_path):
    """When the dispatch singleton lock is already held, a second
    reflect-dispatch exits immediately without firing any tracks.

    Uses a private lock file via REFLECT_DISPATCH_LOCK: the real
    /tmp/reflect-dispatch.lock is held by the live cron dispatcher
    during each tick, and taking it here would skip a real tick.
    """
    lock_path = tmp_path / "reflect-dispatch.lock"
    env = {**os.environ, "REFLECT_DISPATCH_LOCK": str(lock_path)}
    # Acquire the lock ourselves (simulates a running dispatch)
    with open(lock_path, "w") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            # Launch a second dispatch in a subprocess — it should exit immediately.
            result = subprocess.run(
                [sys.executable, "-m", "agent.runtime.dispatch"],
                capture_output=True,
                text=True,
                timeout=10,
                cwd=str(Path(__file__).resolve().parents[3]),
                env=env,
            )
            combined = result.stdout + result.stderr
            assert "dispatch-tick-skip" in combined, (
                f"Expected skip message or clean exit, got:\n{combined}"
            )
            # The key assertion: it must NOT have fired any tracks
            # (no "firing:" lines in output)
            assert "firing:" not in combined, (
                f"Second dispatch should not have fired any tracks\n{combined}"
            )
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)
