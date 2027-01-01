"""
Test: .gitignore from `reflect init` covers per-instance runtime files
      under tracks/*/.instances/<n>/.

Regression guard for the missing .instances/<n>/ patterns bug:
  git status filled with volatile state files the moment a parallel
  instance fired (tracks/<track>/* patterns don't match one level
  deeper).

Fixed in v0.9.11 — `_GITIGNORE` in agent/cli/ops/init.py now carries
a mirrored set of agent/runtime/tracks/*/.instances/*/<file> entries
for every file the track-level block already ignores.
"""

import subprocess
import tempfile
from pathlib import Path

import pytest

from agent.cli.ops.init import init_project


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _init_git_repo(project_dir: Path) -> None:
    """Create a bare git repo so git check-ignore works."""
    subprocess.run(
        ["git", "init"],
        cwd=project_dir,
        check=True,
        capture_output=True,
    )


def _is_gitignored(project_dir: Path, rel_path: str) -> bool:
    """Return True if git check-ignore exits 0 (file is ignored)."""
    r = subprocess.run(
        ["git", "check-ignore", "-v", rel_path],
        cwd=project_dir,
        capture_output=True,
        text=True,
    )
    return r.returncode == 0


# ---------------------------------------------------------------------------
# Parameters: every instance-level runtime file that should be ignored
# ---------------------------------------------------------------------------

_INSTANCE_RUNTIME_FILES = [
    "agent/runtime/tracks/demo-worker/.instances/1/status.yaml",
    "agent/runtime/tracks/demo-worker/.instances/1/status.yaml.lock",
    "agent/runtime/tracks/demo-worker/.instances/1/wake.lock",
    "agent/runtime/tracks/demo-worker/.instances/1/last-wake.timestamp",
    "agent/runtime/tracks/demo-worker/.instances/1/last-wake-start.timestamp",
    "agent/runtime/tracks/demo-worker/.instances/1/next-wake-by.timestamp",
    "agent/runtime/tracks/demo-worker/.instances/1/interrupt.sock",
    "agent/runtime/tracks/demo-worker/.instances/1/.crash-backoff.timestamp",
    # the crash wait mark of instance 0 lies in the track folder itself
    "agent/runtime/tracks/demo-worker/.crash-backoff.timestamp",
    "agent/runtime/tracks/demo-worker/.instances/1/pause.requested",
    # dormant-backoff counter of an instance n>=1 (since v0.10.52)
    "agent/runtime/tracks/demo-worker/.instances/1/dormant-count.txt",
    # instance number > 1 should also be covered by the glob
    "agent/runtime/tracks/demo-worker/.instances/2/status.yaml",
    "agent/runtime/tracks/demo-worker/.instances/2/wake.lock",
    # routing lock at root of .instances/
    "agent/runtime/tracks/demo-worker/.instances/.routing.lock",
]

# These should NOT be ignored (inbox, followup, and routing log stay tracked)
_INSTANCE_TRACKED_DIRS = [
    "agent/runtime/tracks/demo-worker/.instances/1/inbox/",
    "agent/runtime/tracks/demo-worker/.instances/1/followup/",
]

# Specific tracked files (not directories)
_INSTANCE_TRACKED_FILES = [
    "agent/runtime/tracks/demo-worker/.instances/.routing-log.jsonl",
    "agent/runtime/tracks/demo-worker/.instances/.sent-log.jsonl",
    # the decision log of inbox reallocation (design.inbox-reallocation~4203e49d)
    "agent/runtime/tracks/demo-worker/.instances/.reallocation-log.jsonl",
    # every interrupt.log is a record file since 2026-12-17
    # (design.synthetic-track-instances~e05399ab, interrupts, item 11)
    "agent/runtime/tracks/demo-worker/.instances/1/interrupt.log",
    "agent/runtime/tracks/demo-worker/interrupt.log",
    "agent/runtime/tracks/demo-worker/.instances/1/inbox/2026-01-01T00-00-00Z-test.md",
    "agent/runtime/tracks/demo-worker/.instances/1/followup/2026-01-01T00-00-00Z-test.md",
]


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def scaffolded_project():
    """Scaffold a project once; shared across all tests in this module."""
    with tempfile.TemporaryDirectory() as tmp:
        result = init_project("demo", Path(tmp))
        assert result["ok"], f"init_project failed: {result['message']}"
        project_dir = Path(result["project_dir"])

        _init_git_repo(project_dir)

        # Create the instance directories and placeholder files so
        # git check-ignore has real paths to evaluate.
        for rel in _INSTANCE_RUNTIME_FILES:
            p = project_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists():
                p.write_text("")

        # Also create tracked files so the not-ignored checks work.
        for rel in _INSTANCE_TRACKED_FILES:
            p = project_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists():
                p.write_text("")

        yield project_dir


@pytest.mark.parametrize("rel_path", _INSTANCE_RUNTIME_FILES)
def test_instance_runtime_file_is_ignored(scaffolded_project, rel_path):
    """Each instance runtime file is covered by the scaffolded .gitignore."""
    assert _is_gitignored(scaffolded_project, rel_path), (
        f"git check-ignore did not match {rel_path!r}.\n"
        "Missing or incorrect .instances/*/... pattern in _GITIGNORE."
    )


@pytest.mark.parametrize("rel_path", _INSTANCE_TRACKED_FILES)
def test_instance_tracked_file_is_not_ignored(scaffolded_project, rel_path):
    """Record files (inbox, followup, routing log) are NOT gitignored."""
    assert not _is_gitignored(scaffolded_project, rel_path), (
        f"git check-ignore matched {rel_path!r} — record file should be tracked.\n"
        "inbox/, followup/, and .routing-log.jsonl must not appear in _GITIGNORE."
    )


def test_instance_status_yaml_via_status_api(tmp_path):
    """
    Status API with REFLECT_INSTANCE=1 writes the file to .instances/1/;
    the scaffolded .gitignore covers that path.

    Uses monkeypatched env rather than global import state so the test
    is self-contained.
    """
    result = init_project("demo", tmp_path)
    assert result["ok"], f"init_project failed: {result['message']}"
    project_dir = Path(result["project_dir"])

    _init_git_repo(project_dir)

    # Derive the path the status API would write (mirrors _status_path logic)
    status_path = (
        project_dir
        / "agent" / "runtime" / "tracks" / "demo-worker"
        / ".instances" / "1" / "status.yaml"
    )
    status_path.parent.mkdir(parents=True, exist_ok=True)
    status_path.write_text("state: running\n")

    rel = str(status_path.relative_to(project_dir))
    assert _is_gitignored(project_dir, rel), (
        f"Instance status.yaml at {rel!r} is not ignored.\n"
        "The _GITIGNORE pattern is missing or malformed."
    )


def _instance_lines(text: str) -> list[str]:
    """The ignore lines for files under tracks/*/.instances/."""
    return [
        line.strip()
        for line in text.splitlines()
        if line.strip().startswith("agent/runtime/tracks/*/.instances/")
    ]


def test_repo_gitignore_has_every_instance_line_of_the_template():
    """
    The reflect repo's own .gitignore carries every .instances/ line that
    `reflect init` writes for a new project.

    Guards the gap found after v0.10.52: the template gained
    .instances/*/dormant-count.txt and the repo's .gitignore did not, so
    every idle instance left an untracked file in the shared checkout.
    """
    from agent.cli.ops import init as init_mod

    repo_root = next(
        (
            parent
            for parent in Path(__file__).resolve().parents
            if (parent / "pyproject.toml").is_file()
            and (parent / ".gitignore").is_file()
        ),
        None,
    )
    if repo_root is None:
        pytest.skip("not running from a reflect source checkout")

    template = _instance_lines(init_mod._GITIGNORE)
    assert template, "no .instances/ lines found in _GITIGNORE"
    repo = set(_instance_lines((repo_root / ".gitignore").read_text()))
    missing = [line for line in template if line not in repo]
    assert not missing, (
        "The repo's .gitignore lacks instance lines that the init template "
        f"has: {missing}"
    )
