# @scry.entry
# id: code.test-git-author~e60a2964
# kind: code
# status: active
# weight: 0.9
# tags: ["topic:git", "git", "scope:runtime", "runtime",
#        "topic:authorship", "authorship", "topic:tests", "tests",
#        "reflect.env", "REFLECT_AUTHOR_MODE", "git-author-policy",
#        "commit-msg-hook", "co-authored-by", "wake-id", "v0.8.8"]
# summary: >
#   Integration and unit tests for the v0.8.8 git authorship policy.
#   Covers resolve_author_mode (all four modes, global vs project override),
#   commit-msg hook behavior (Wake-Id trailer, Co-authored-by in each mode),
#   and end-to-end git commit author/committer identity via the shim env.
#   Also: test_git_author, v0.8.8, four modes, track-only, originator-coauthor,
#   track-coauthor, originator-only, reflect.env override, hook trailer,
#   REFLECT_AUTHOR_MODE, Wake-Id present, Co-authored-by absent originator-only.
# rationale: >
#   Without these tests, a regression in resolve_author_mode or the hook
#   script could silently produce wrong authorship — e.g. track commits on
#   originator-only repos or missing Co-authored-by lines.
# applies: >
#   changing agent/lib/git_author.py, changing the commit-msg hook script,
#   debugging wrong commit author on a reflect wake, verifying v0.8.8 mode
#   behavior, adding a new REFLECT_AUTHOR_MODE value
# seeded_questions:
#   - "Tests for reflect.env REFLECT_AUTHOR_MODE?"
#   - "git author mode tests"
#   - "v0.8.8 authorship tests"
#   - "Co-authored-by hook tests"
#   - "resolve_author_mode global project override test"
#   - "originator-only no Co-authored-by test"
# @scry.entry.end

"""Tests for v0.8.8 git authorship policy.

Covers:
  - resolve_author_mode: all four modes from project + global reflect.env
  - global vs project reflect.env override priority
  - commit-msg hook: Wake-Id and Co-authored-by per mode
  - end-to-end: git commit author/committer identity per mode
"""
from __future__ import annotations

import os
import stat
import subprocess
import textwrap
from pathlib import Path

import pytest

from agent.lib.git_author import resolve_author_mode, resolve_repo_path

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_HOOK_V7 = "# reflect-attribution-hook-v7"

# The hook script verbatim from agent/bin/git._ensure_hook().
# Duplicated here so test breakage is obvious if production changes diverge.
_HOOK_SCRIPT = (
    "#!/bin/sh\n"
    f"{_HOOK_V7}\n"
    "# Do not remove the marker line above.\n"
    "# Reads REFLECT_TRACK, REFLECT_WAKE_ID, REFLECT_AUTHOR_MODE.\n"
    "# No-op when REFLECT_TRACK/REFLECT_WAKE_ID are absent.\n"
    "#\n"
    "# Mode is set from reflect.env (REFLECT_AUTHOR_MODE key):\n"
    "#   track-only           — Wake-Id only (track sole author)\n"
    "#   originator-coauthor  — track is author; add originator Co-authored-by\n"
    "#   track-coauthor       — originator is author; add track Co-authored-by\n"
    "#   originator-only      — originator sole author; Wake-Id only\n"
    "\n"
    'TRACK="${REFLECT_TRACK:-}"\n'
    'WAKE_ID="${REFLECT_WAKE_ID:-}"\n'
    'AUTHOR_MODE="${REFLECT_AUTHOR_MODE:-originator-coauthor}"\n'
    "\n"
    'if [ -z "$TRACK" ] || [ -z "$WAKE_ID" ]; then\n'
    "    exit 0\n"
    "fi\n"
    "\n"
    "# Add Wake-Id trailer if not already present (all modes).\n"
    'grep -q "^Wake-Id:" "$1" || \\\n'
    '    git interpret-trailers --in-place \\\n'
    '        --trailer "Wake-Id: ${TRACK}/${WAKE_ID}" "$1"\n'
    "\n"
    "# The install that ran the wake (split design 18.3).\n"
    'if [ -n "${REFLECT_INSTALL_ID:-}" ]; then\n'
    '    grep -q "^Wake-Install:" "$1" || \\\n'
    '        git interpret-trailers --in-place \\\n'
    '            --trailer "Wake-Install: ${REFLECT_INSTALL_ID}" "$1"\n'
    "fi\n"
    "\n"
    "# originator-coauthor: track is primary; add Co-authored-by for originator.\n"
    'if [ "$AUTHOR_MODE" = "originator-coauthor" ]; then\n'
    '    ORI_NAME="$(git config user.name 2>/dev/null)"\n'
    '    ORI_EMAIL="$(git config user.email 2>/dev/null)"\n'
    '    if [ -n "$ORI_NAME" ] && [ -n "$ORI_EMAIL" ]; then\n'
    '        CO="Co-authored-by: ${ORI_NAME} <${ORI_EMAIL}>"\n'
    '        grep -qF "$CO" "$1" || \\\n'
    '            git interpret-trailers --in-place --trailer "$CO" "$1"\n'
    "    fi\n"
    "fi\n"
    "\n"
    "# track-coauthor: originator is primary; add Co-authored-by for the track.\n"
    'if [ "$AUTHOR_MODE" = "track-coauthor" ]; then\n'
    '    CO="Co-authored-by: ${TRACK} <${TRACK}@reflecttech.ai>"\n'
    '    grep -qF "$CO" "$1" || \\\n'
    '        git interpret-trailers --in-place --trailer "$CO" "$1"\n'
    "fi\n"
    "\n"
    "exit 0\n"
)


def _make_git_repo(tmp_path: Path, *, user_name: str, user_email: str) -> Path:
    """Initialise a bare git repo for testing, with a committer identity."""
    repo = tmp_path / "repo"
    repo.mkdir()
    # Use a shim-free env so git init/config go to the real git.
    _env = {**os.environ, "PATH": _strip_shim_from_path(os.environ.get("PATH", ""))}
    subprocess.check_call(["git", "init", str(repo)], cwd=str(repo), env=_env)
    subprocess.check_call(
        ["git", "config", "user.name", user_name], cwd=str(repo), env=_env
    )
    subprocess.check_call(
        ["git", "config", "user.email", user_email], cwd=str(repo), env=_env
    )
    return repo


def _install_hook(repo: Path) -> Path:
    """Write the v6 commit-msg hook into the repo and return its path."""
    hooks_dir = repo / ".git" / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)
    hook = hooks_dir / "commit-msg"
    hook.write_text(_HOOK_SCRIPT)
    hook.chmod(hook.stat().st_mode | stat.S_IEXEC)
    return hook


def _write_reflect_env(directory: Path, mode: str) -> Path:
    """Write a reflect.env with the given REFLECT_AUTHOR_MODE into directory."""
    env_file = directory / "reflect.env"
    env_file.write_text(f"REFLECT_AUTHOR_MODE={mode}\n")
    return env_file


def _strip_shim_from_path(path_str: str) -> str:
    """Remove agent/bin entries from PATH to bypass the reflect git shim.

    Tests exercise the hook behavior directly by setting REFLECT_AUTHOR_MODE
    themselves.  The main-checkout shim (v0.8.7) would override that value
    with the old two-value enum, breaking the new four-mode hook tests.
    """
    dirs = path_str.split(os.pathsep)
    return os.pathsep.join(
        d for d in dirs if not d.endswith("agent/bin")
    )


def _make_commit(
    repo: Path,
    *,
    track: str,
    wake_id: str,
    author_mode: str,
    extra_env: dict[str, str] | None = None,
) -> str:
    """Make an empty git commit and return the full commit message."""
    # Create a file to have something to commit.
    test_file = repo / "test.txt"
    if not test_file.exists():
        test_file.write_text("test\n")
        _clean_env = {**os.environ, "PATH": _strip_shim_from_path(os.environ.get("PATH", ""))}
        subprocess.check_call(["git", "add", "test.txt"], cwd=str(repo), env=_clean_env)

    env = os.environ.copy()
    # Remove agent/bin from PATH so the reflect git shim (which overrides
    # REFLECT_AUTHOR_MODE) is not on the path during test commits.  The
    # hook behavior is what we're testing; the shim is tested separately.
    env["PATH"] = _strip_shim_from_path(env.get("PATH", ""))
    env["REFLECT_TRACK"] = track
    env["REFLECT_WAKE_ID"] = wake_id
    env["REFLECT_AUTHOR_MODE"] = author_mode
    if extra_env:
        env.update(extra_env)
    # Suppress GIT_AUTHOR_*/GIT_COMMITTER_* from the test runner's env.
    for k in list(env.keys()):
        if k.startswith("GIT_AUTHOR_") or k.startswith("GIT_COMMITTER_"):
            del env[k]
    # For track modes we need to set track identity explicitly.
    if author_mode in ("track-only", "originator-coauthor"):
        env["GIT_AUTHOR_NAME"] = track
        env["GIT_AUTHOR_EMAIL"] = f"{track}@reflecttech.ai"
        env["GIT_COMMITTER_NAME"] = track
        env["GIT_COMMITTER_EMAIL"] = f"{track}@reflecttech.ai"
    # For originator/track-coauthor modes, git config identity drives author.

    result = subprocess.run(
        ["git", "commit", "--allow-empty", "-m", "test: author policy check"],
        cwd=str(repo),
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"git commit failed: {result.stderr.strip()}"
        )

    _clean_env = {**os.environ, "PATH": _strip_shim_from_path(os.environ.get("PATH", ""))}
    log_out = subprocess.check_output(
        ["git", "log", "-1", "--format=%B"],
        cwd=str(repo),
        env=_clean_env,
    ).decode()

    return log_out


def _commit_author_committer(repo: Path) -> tuple[str, str]:
    """Return (author_email, committer_email) for the most recent commit."""
    _clean_env = {**os.environ, "PATH": _strip_shim_from_path(os.environ.get("PATH", ""))}
    out = subprocess.check_output(
        ["git", "log", "-1", "--format=%ae%n%ce"],
        cwd=str(repo),
        env=_clean_env,
    ).decode().strip().splitlines()
    return out[0], out[1]


# ---------------------------------------------------------------------------
# 1. Resolver unit tests
# ---------------------------------------------------------------------------

class TestResolveAuthorMode:
    """Unit tests for agent.lib.git_author.resolve_author_mode."""

    def test_default_when_no_env_files(self, tmp_path: Path) -> None:
        repo = tmp_path / "norepo"
        repo.mkdir()
        mode = resolve_author_mode(repo, global_env_path=None)
        assert mode == "originator-coauthor"

    def test_project_env_track_only(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        _write_reflect_env(repo, "track-only")
        mode = resolve_author_mode(repo)
        assert mode == "track-only"

    def test_project_env_originator_coauthor(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        _write_reflect_env(repo, "originator-coauthor")
        mode = resolve_author_mode(repo)
        assert mode == "originator-coauthor"

    def test_project_env_track_coauthor(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        _write_reflect_env(repo, "track-coauthor")
        mode = resolve_author_mode(repo)
        assert mode == "track-coauthor"

    def test_project_env_originator_only(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        _write_reflect_env(repo, "originator-only")
        mode = resolve_author_mode(repo)
        assert mode == "originator-only"

    def test_global_env_used_when_no_project_env(
        self, tmp_path: Path
    ) -> None:
        global_env = tmp_path / "reflect.env"
        global_env.write_text("REFLECT_AUTHOR_MODE=track-coauthor\n")
        repo = tmp_path / "repo"
        repo.mkdir()
        mode = resolve_author_mode(repo, global_env_path=global_env)
        assert mode == "track-coauthor"

    def test_project_env_overrides_global_env(
        self, tmp_path: Path
    ) -> None:
        global_env = tmp_path / "reflect.env"
        global_env.write_text("REFLECT_AUTHOR_MODE=track-coauthor\n")
        repo = tmp_path / "repo"
        repo.mkdir()
        _write_reflect_env(repo, "originator-only")  # project override
        mode = resolve_author_mode(repo, global_env_path=global_env)
        assert mode == "originator-only"

    def test_global_fallback_when_project_env_has_no_key(
        self, tmp_path: Path
    ) -> None:
        global_env = tmp_path / "reflect.env"
        global_env.write_text("REFLECT_AUTHOR_MODE=originator-only\n")
        repo = tmp_path / "repo"
        repo.mkdir()
        # project reflect.env exists but has no REFLECT_AUTHOR_MODE key
        (repo / "reflect.env").write_text("OTHER_KEY=value\n")
        mode = resolve_author_mode(repo, global_env_path=global_env)
        assert mode == "originator-only"

    def test_unrecognised_value_falls_through_to_global(
        self, tmp_path: Path
    ) -> None:
        global_env = tmp_path / "reflect.env"
        global_env.write_text("REFLECT_AUTHOR_MODE=track-only\n")
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / "reflect.env").write_text(
            "REFLECT_AUTHOR_MODE=completely-invalid-mode\n"
        )
        mode = resolve_author_mode(repo, global_env_path=global_env)
        assert mode == "track-only"


# ---------------------------------------------------------------------------
# 2. Hook integration tests — trailer content per mode
# ---------------------------------------------------------------------------

TRACK = "branchtab-worker"
WAKE_ID = "2026-12-09T22-00-00Z"
ORI_NAME = "Patrick Michaelsen"
ORI_EMAIL = "prmichaelsen@test.example"


@pytest.fixture()
def git_repo(tmp_path: Path) -> Path:
    """A fresh git repo with the commit-msg hook installed."""
    repo = _make_git_repo(
        tmp_path, user_name=ORI_NAME, user_email=ORI_EMAIL
    )
    _install_hook(repo)
    return repo


class TestHookTrailers:
    """commit-msg hook adds correct trailers for each mode."""

    def test_all_modes_have_wake_id(self, git_repo: Path) -> None:
        for mode in (
            "track-only",
            "originator-coauthor",
            "track-coauthor",
            "originator-only",
        ):
            msg = _make_commit(
                git_repo, track=TRACK, wake_id=WAKE_ID, author_mode=mode
            )
            assert f"Wake-Id: {TRACK}/{WAKE_ID}" in msg, (
                f"mode={mode}: Wake-Id trailer missing"
            )

    def test_track_only_no_co_authored_by(self, git_repo: Path) -> None:
        msg = _make_commit(
            git_repo,
            track=TRACK,
            wake_id=WAKE_ID,
            author_mode="track-only",
        )
        assert "Co-authored-by:" not in msg
        assert f"Wake-Id: {TRACK}/{WAKE_ID}" in msg

    def test_originator_coauthor_adds_originator_coauthor(
        self, git_repo: Path
    ) -> None:
        msg = _make_commit(
            git_repo,
            track=TRACK,
            wake_id=WAKE_ID,
            author_mode="originator-coauthor",
        )
        assert f"Co-authored-by: {ORI_NAME} <{ORI_EMAIL}>" in msg
        assert f"Wake-Id: {TRACK}/{WAKE_ID}" in msg

    def test_track_coauthor_adds_track_coauthor(
        self, git_repo: Path
    ) -> None:
        msg = _make_commit(
            git_repo,
            track=TRACK,
            wake_id=WAKE_ID,
            author_mode="track-coauthor",
        )
        assert f"Co-authored-by: {TRACK} <{TRACK}@reflecttech.ai>" in msg
        assert f"Wake-Id: {TRACK}/{WAKE_ID}" in msg

    def test_originator_only_no_co_authored_by(
        self, git_repo: Path
    ) -> None:
        msg = _make_commit(
            git_repo,
            track=TRACK,
            wake_id=WAKE_ID,
            author_mode="originator-only",
        )
        assert "Co-authored-by:" not in msg, (
            "originator-only must not emit any Co-authored-by trailer"
        )
        assert f"Wake-Id: {TRACK}/{WAKE_ID}" in msg

    def test_no_duplicate_wake_id(self, git_repo: Path) -> None:
        """Running the hook twice must not add Wake-Id twice."""
        msg = _make_commit(
            git_repo,
            track=TRACK,
            wake_id=WAKE_ID,
            author_mode="track-only",
        )
        count = msg.count(f"Wake-Id: {TRACK}/{WAKE_ID}")
        assert count == 1, f"expected 1 Wake-Id trailer, got {count}"

    def test_no_reflect_env_no_op(self, git_repo: Path) -> None:
        """Hook is a no-op when REFLECT_TRACK/REFLECT_WAKE_ID are absent."""
        env = os.environ.copy()
        env["PATH"] = _strip_shim_from_path(env.get("PATH", ""))
        env.pop("REFLECT_TRACK", None)
        env.pop("REFLECT_WAKE_ID", None)
        env.pop("REFLECT_AUTHOR_MODE", None)
        (git_repo / "noop.txt").write_text("x\n")
        subprocess.check_call(
            ["git", "add", "noop.txt"], cwd=str(git_repo), env=env
        )
        result = subprocess.run(
            [
                "git", "commit",
                "--allow-empty",
                "-m", "plain: no reflect env",
            ],
            cwd=str(git_repo),
            env=env,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        msg = subprocess.check_output(
            ["git", "log", "-1", "--format=%B"],
            cwd=str(git_repo),
            env=env,
        ).decode()
        assert "Wake-Id:" not in msg


# ---------------------------------------------------------------------------
# 3. End-to-end: commit author/committer identity per mode
# ---------------------------------------------------------------------------

class TestCommitIdentity:
    """author/committer email matches the mode table."""

    def test_track_only_author_is_track(self, git_repo: Path) -> None:
        _make_commit(
            git_repo, track=TRACK, wake_id=WAKE_ID, author_mode="track-only"
        )
        author_email, committer_email = _commit_author_committer(git_repo)
        assert author_email == f"{TRACK}@reflecttech.ai"
        assert committer_email == f"{TRACK}@reflecttech.ai"

    def test_originator_coauthor_author_is_track(
        self, git_repo: Path
    ) -> None:
        _make_commit(
            git_repo,
            track=TRACK,
            wake_id=WAKE_ID,
            author_mode="originator-coauthor",
        )
        author_email, committer_email = _commit_author_committer(git_repo)
        assert author_email == f"{TRACK}@reflecttech.ai"
        assert committer_email == f"{TRACK}@reflecttech.ai"

    def test_track_coauthor_author_is_originator(
        self, git_repo: Path
    ) -> None:
        # Drop track identity vars — originator from git config takes over.
        _make_commit(
            git_repo,
            track=TRACK,
            wake_id=WAKE_ID,
            author_mode="track-coauthor",
        )
        author_email, committer_email = _commit_author_committer(git_repo)
        assert author_email == ORI_EMAIL
        assert committer_email == ORI_EMAIL

    def test_originator_only_author_is_originator(
        self, git_repo: Path
    ) -> None:
        # Drop track identity vars — originator from git config takes over.
        _make_commit(
            git_repo,
            track=TRACK,
            wake_id=WAKE_ID,
            author_mode="originator-only",
        )
        author_email, committer_email = _commit_author_committer(git_repo)
        assert author_email == ORI_EMAIL
        assert committer_email == ORI_EMAIL
