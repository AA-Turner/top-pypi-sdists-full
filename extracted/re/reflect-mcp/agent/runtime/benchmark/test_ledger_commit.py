# <!-- @scry.entry
# id: code.test-benchmark-record-rebuild~cb0652c9
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:benchmark-ledger"
#   - "benchmark-ledger"
#   - "topic:tests"
#   - "tests"
#   - "ledger-commit"
# summary: >
#   Test of the ledger commit round (unit C, C4): it commits ledger files
#   only, leaves other staged and changed files alone, and commits a new
#   ledger file. The row rebuild tests this file once held went with the
#   rows (unit U4 of design.event-log-in-scry). Also: test_ledger_commit,
#   ledger commit test, unit C.
# rationale: >
#   The ledgers are the record, so their commit must not sweep up other
#   processes' staged files.
# applies: >
#   changing the ledger commit round
# seeded_questions:
#   - "test ledger commit holds ledger files only"
# @scry.entry.end -->
"""The ledger commit round commits ledger files only.

Run:
    uv run pytest agent/runtime/benchmark/test_ledger_commit.py -q
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from agent.runtime.benchmark import ledger_commit
from agent.runtime.benchmark import record_ledger as rl


def g(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, check=True,
                          capture_output=True, text=True).stdout


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "agent/runtime/tracks/worker/state").mkdir(parents=True)
    g(root, "init", "-q", "-b", "main")
    for key, val in (("user.email", "test@test.invalid"), ("user.name", "Test"),
                     ("commit.gpgsign", "false")):
        g(root, "config", key, val)
    (root / "README.md").write_text("a project\n")
    g(root, "add", "README.md")
    g(root, "commit", "-q", "-m", "init")
    return root


def test_round_commits_ledger_files_only(repo):
    ledger = repo / "agent/runtime/tracks/worker/state" / rl.LEDGER_NAME
    ledger.write_text('{"event": "attribute", "wake_id": "w1"}\n')
    (repo / "agent/runtime/tracks/worker/state/decisions.yaml").write_text("- id: x\n")
    (repo / "staged.txt").write_text("another process staged this\n")
    g(repo, "add", "staged.txt")
    (repo / "README.md").write_text("changed, not staged\n")
    rec = ledger_commit.run_round(repo)
    assert rec["outcome"] == "committed" and rec["files"] == 1
    assert g(repo, "log", "-1", "--format=%s").startswith("ledger: ")
    assert g(repo, "show", "--name-only", "--format=", "HEAD").split() == [
        f"agent/runtime/tracks/worker/state/{rl.LEDGER_NAME}"]
    status = g(repo, "status", "--porcelain")
    assert "A  staged.txt" in status and " M README.md" in status
    assert ledger_commit.run_round(repo)["outcome"] == "nothing"
    with open(ledger, "a") as fh:  # a changed ledger and a new unowned one
        fh.write('{"event": "attribute", "wake_id": "w2"}\n')
    (repo / ledger_commit.UNOWNED_REL).write_text('{"event": "snapshot", "doc": "d"}\n')
    rec = ledger_commit.run_round(repo)
    assert rec["outcome"] == "committed" and rec["files"] == 2
    assert "staged.txt" not in g(repo, "show", "--name-only", "--format=", "HEAD")
    assert len((repo / ledger_commit.LOG_REL).read_text().splitlines()) == 3
