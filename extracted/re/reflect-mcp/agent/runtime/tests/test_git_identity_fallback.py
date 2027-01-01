# @scry.entry
# id: code.test-git-identity-fallback~14b2433d
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:git", "git", "topic:authorship", "authorship", "topic:tests", "tests"]
# summary: >
#   Runs the real agent/bin/git shim on fresh repositories with no git identity
#   and an empty HOME: in the originator-is-author modes the commit succeeds as
#   the originator from the reflect instance folder's git config, with the track
#   in Co-authored-by (also from a linked worktree). Also: Author identity
#   unknown, no user.email, fallback_identity, track-coauthor, originator-only,
#   question 1404.
# rationale: >
#   On 2026-12-29 wake commits failed in most product repos once the originator
#   chose track-coauthor, because this box has no global git identity.
# applies: >
#   changing agent/bin/git, changing fallback_identity, debugging the author of
#   a wake commit
# seeded_questions:
#   - "test for Author identity unknown in a wake"
#   - "Which identity does a wake commit use in a repo with no user.email?"
# @scry.entry.end
"""A wake's commit works in a repository that configures no identity."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SHIM = Path(__file__).resolve().parents[2] / "bin" / "git"
REAL_GIT = next(
    str(Path(d) / "git")
    for d in os.environ.get("PATH", "").split(os.pathsep)
    if (Path(d) / "git").is_file() and not d.endswith("agent/bin")
)
TRACK = "some-worker <some-worker@reflecttech.ai>"
ORIGINATOR = "Orig Inator <orig@example.com>"


@pytest.fixture
def box(tmp_path: Path):
    """An empty HOME, an instance folder with an identity, a repo without one."""
    home, instance, repo = (tmp_path / n for n in ("home", "instance", "repo"))
    for d in (home, instance, repo):
        d.mkdir()
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("GIT_", "REFLECT_", "XDG_")) and k != "EMAIL"}
    env.update(HOME=str(home), GIT_CONFIG_NOSYSTEM="1")

    def real(*args: str, cwd: Path) -> str:
        return subprocess.run(
            [REAL_GIT, *args], cwd=cwd, env=env, check=True,
            capture_output=True, text=True).stdout.strip()

    for d in (instance, repo):
        real("init", "-q", cwd=d)
    real("config", "user.name", "Orig Inator", cwd=instance)
    real("config", "user.email", "orig@example.com", cwd=instance)
    # git must not invent an identity from the host name.
    real("config", "user.useConfigOnly", "true", cwd=repo)

    wake_env = dict(
        env,
        REFLECT_PROJECT=str(instance),
        REFLECT_REAL_GIT=REAL_GIT,
        REFLECT_AUTHOR_MODE="track-coauthor",
        REFLECT_TRACK="some-worker",
        REFLECT_WAKE_ID="wake-1",
        GIT_AUTHOR_NAME="some-worker",
        GIT_AUTHOR_EMAIL="some-worker@reflecttech.ai",
        GIT_COMMITTER_NAME="some-worker",
        GIT_COMMITTER_EMAIL="some-worker@reflecttech.ai",
    )

    def commit(cwd: Path, *lead: str, **extra: str):
        return subprocess.run(
            [sys.executable, str(SHIM), *lead, "commit", "--allow-empty",
             "-m", "work"],
            cwd=cwd, env={**wake_env, **extra}, capture_output=True, text=True)

    def who(cwd: Path) -> list[str]:
        return real(
            "log", "-1",
            "--format=%an <%ae>%n%cn <%ce>%n%(trailers:key=Co-authored-by,valueonly)",
            cwd=cwd).splitlines()

    class Box:
        pass

    b = Box()
    b.repo, b.instance, b.real, b.commit, b.who = repo, instance, real, commit, who
    return b


def test_originator_is_author_and_track_is_coauthor(box) -> None:
    done = box.commit(box.repo)
    assert done.returncode == 0, done.stderr
    assert box.who(box.repo) == [ORIGINATOR, ORIGINATOR, TRACK]


def test_originator_only_has_no_coauthor(box) -> None:
    done = box.commit(box.repo, REFLECT_AUTHOR_MODE="originator-only")
    assert done.returncode == 0, done.stderr
    assert box.who(box.repo) == [ORIGINATOR, ORIGINATOR]


def test_linked_worktree_gets_the_trailer(box, tmp_path: Path) -> None:
    """The shim is only ever run from the worktree, never the main checkout."""
    box.real("-c", "user.name=a", "-c", "user.email=a@b", "commit", "-q",
             "--allow-empty", "-m", "first", cwd=box.repo)
    tree = tmp_path / "tree"
    box.real("worktree", "add", "-q", str(tree), cwd=box.repo)
    done = box.commit(tree)
    assert done.returncode == 0, done.stderr
    assert box.who(tree) == [ORIGINATOR, ORIGINATOR, TRACK]


def test_dash_C_from_outside_the_repo(box, tmp_path: Path) -> None:
    done = box.commit(tmp_path, "-C", str(box.repo))
    assert done.returncode == 0, done.stderr
    assert box.who(box.repo)[0] == ORIGINATOR


def test_the_repo_identity_wins(box) -> None:
    box.real("config", "user.name", "Repo Owner", cwd=box.repo)
    box.real("config", "user.email", "owner@example.com", cwd=box.repo)
    done = box.commit(box.repo)
    assert done.returncode == 0, done.stderr
    assert box.who(box.repo)[0] == "Repo Owner <owner@example.com>"


def test_identity_given_on_the_command_line_wins(box) -> None:
    done = box.commit(
        box.repo, "-c", "user.name=Cli", "-c", "user.email=cli@example.com")
    assert done.returncode == 0, done.stderr
    assert box.who(box.repo)[0] == "Cli <cli@example.com>"


def test_no_identity_anywhere_still_fails(box) -> None:
    shutil.rmtree(box.instance / ".git")
    done = box.commit(box.repo)
    assert done.returncode != 0
    assert "identity unknown" in done.stderr
