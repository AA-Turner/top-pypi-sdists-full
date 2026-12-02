"""Tests for the session-contract hook guard (``.claude/hooks/session-guard.mjs``).

The guard is driven through ``node`` exactly as Claude Code runs it: hook JSON on stdin,
exit 2 plus stderr to block, exit 0 to allow. A missing ``node`` fails these tests in CI
(``GITHUB_ACTIONS`` or ``CI`` set to ``true``), so a runner that lost it cannot pass by
skipping, and skips them elsewhere, such as a session VM or a developer machine.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = REPO_ROOT / "src" / "methodology_framework" / "templates"
GUARD_TEMPLATE = TEMPLATES / "claude_hooks" / "session-guard.mjs"
SETTINGS_TEMPLATE = TEMPLATES / "claude_settings" / "settings.json"

GUARD_COMMAND = "node .claude/hooks/session-guard.mjs"
STOP_LINE_PREFIX = "session contract: '"
STOP_LINE_SUFFIX = (
    "' is a stop line (.flywheel/session-contract.md § Stop lines). The owner runs it, "
    "or grants an envelope in .claude/session-envelope.local.json."
)
GUARD_EDIT_MESSAGE = "session contract: the session may not edit its own guard or envelope"
START_LINE = (
    "Flywheel session contract in force: act on an imperative in the same turn; a question "
    "gets an answer; sequences need an envelope; stop lines are enforced by hooks "
    "(.flywheel/session-contract.md)."
)
ENVELOPE_REL = Path(".claude") / "session-envelope.local.json"
NODE_MISSING = "node is not on PATH; the session-guard tests require node >= 18"


def node_gate(node_path: str | None, environ: Mapping[str, str]) -> Literal["run", "fail", "skip"]:
    if node_path is not None:
        return "run"
    if environ.get("GITHUB_ACTIONS") == "true" or environ.get("CI") == "true":
        return "fail"
    return "skip"


@pytest.fixture(autouse=True)
def _require_node() -> None:
    gate = node_gate(shutil.which("node"), os.environ)
    if gate == "fail":
        pytest.fail(NODE_MISSING)
    if gate == "skip":
        pytest.skip(NODE_MISSING)


def _run(
    cwd: Path,
    payload: dict[str, object] | str | None = None,
    args: tuple[str, ...] = (),
) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    stdin = payload if isinstance(payload, str) or payload is None else json.dumps(payload)
    return subprocess.run(
        ["node", str(GUARD_TEMPLATE), *args],
        input=stdin or "",
        capture_output=True,
        text=True,
        cwd=cwd,
        env=env,
        timeout=30,
        check=False,
    )


def _bash(cwd: Path, command: str) -> subprocess.CompletedProcess[str]:
    return _run(
        cwd,
        {
            "session_id": "s",
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": command, "description": "x"},
        },
    )


def _tool(
    cwd: Path, tool_name: str, tool_input: dict[str, object]
) -> subprocess.CompletedProcess[str]:
    return _run(
        cwd,
        {"hook_event_name": "PreToolUse", "tool_name": tool_name, "tool_input": tool_input},
    )


def _write_envelope(cwd: Path, envelope: dict[str, object] | str) -> None:
    path = cwd / ENVELOPE_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    text = envelope if isinstance(envelope, str) else json.dumps(envelope)
    path.write_text(text, encoding="utf-8")


def _iso(delta: timedelta) -> str:
    return (datetime.now(UTC) + delta).isoformat()


def _assert_stop_line(result: subprocess.CompletedProcess[str]) -> None:
    assert result.returncode == 2, result.stderr
    assert STOP_LINE_PREFIX in result.stderr
    assert STOP_LINE_SUFFIX in result.stderr


# --- Bash stop lines -------------------------------------------------------------------

BASH_DENY_FAMILIES = {
    "commit": "git commit -m 'wip'",
    "push": "git push origin main",
    "push_two_spaces": "git  push",
    "push_force_with_lease": "git push --force-with-lease",
    "push_with_C": "git -C sub push",
    "push_no_pager": "git --no-pager push",
    "reset_hard": "git reset --hard HEAD~1",
    "clean_force": "git clean -fdx",
    "checkout_dot": "git checkout -- .",
    "rebase": "git rebase main",
    "merge": "git merge feature",
    "branch_delete_force": "git branch -D old",
    "branch_delete": "git branch -d old",
    "tag_delete": "git tag -d v1",
    "rm_recursive": "rm -rf build",
    "remove_item_recurse": "Remove-Item .\\build -Recurse -Force",
    "rmdir_s": "rmdir /s /q build",
    "chained": "git status && git push",
}


@pytest.mark.parametrize("command", BASH_DENY_FAMILIES.values(), ids=BASH_DENY_FAMILIES.keys())
def test_bash_stop_line_is_denied(tmp_path: Path, command: str) -> None:
    _assert_stop_line(_bash(tmp_path, command))


@pytest.mark.parametrize(
    "command", ["/usr/bin/git push", "C:\\Program Files\\Git\\bin\\git.exe push origin"]
)
def test_bash_git_by_path_is_denied(tmp_path: Path, command: str) -> None:
    _assert_stop_line(_bash(tmp_path, command))


def test_bash_deny_names_the_matched_text(tmp_path: Path) -> None:
    result = _bash(tmp_path, "git push origin main")
    assert "'git push" in result.stderr


READ_ONLY_GIT = [
    "git status",
    "git diff HEAD~1",
    "git log --oneline -5",
    "git show HEAD",
    "git ls-remote origin",
    "git rev-parse HEAD",
    "git merge-base main HEAD",
    "git fetch origin",
]


@pytest.mark.parametrize("command", READ_ONLY_GIT)
def test_read_only_git_passes(tmp_path: Path, command: str) -> None:
    result = _bash(tmp_path, command)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""


@pytest.mark.parametrize(
    "command",
    [
        "echo hi > .claude/session-envelope.local.json",
        "echo hi >> .claude/settings.json",
        "echo hi | tee .claude/hooks/session-guard.mjs",
    ],
)
def test_bash_write_into_guard_paths_is_denied(tmp_path: Path, command: str) -> None:
    result = _bash(tmp_path, command)
    assert result.returncode == 2
    assert GUARD_EDIT_MESSAGE in result.stderr


def test_bash_write_into_guard_paths_ignores_envelope(tmp_path: Path) -> None:
    _write_envelope(
        tmp_path,
        {
            "reason": "r",
            "granted_by": "o",
            "granted_at": _iso(timedelta(0)),
            "expires_at": _iso(timedelta(hours=1)),
            "allow": [".*"],
        },
    )
    result = _bash(tmp_path, "echo {} > .claude/session-envelope.local.json")
    assert result.returncode == 2
    assert GUARD_EDIT_MESSAGE in result.stderr


# --- External-write stop lines ---------------------------------------------------------


def test_mcp_write_is_denied(tmp_path: Path) -> None:
    result = _tool(tmp_path, "mcp__abc123__transitionJiraIssue", {"issueIdOrKey": "X-1"})
    _assert_stop_line(result)
    assert "mcp__abc123__transitionJiraIssue" in result.stderr


def test_mcp_read_passes(tmp_path: Path) -> None:
    result = _tool(tmp_path, "mcp__abc123__getJiraIssue", {"issueIdOrKey": "X-1"})
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""


# --- The envelope ----------------------------------------------------------------------


def _valid_envelope(**overrides: object) -> dict[str, object]:
    envelope: dict[str, object] = {
        "reason": "release sequence approved in chat",
        "granted_by": "owner",
        "granted_at": _iso(timedelta(0)),
        "expires_at": _iso(timedelta(hours=1)),
        "allow": [r"^git push\b"],
    }
    envelope.update(overrides)
    return envelope


def test_valid_envelope_permits(tmp_path: Path) -> None:
    _write_envelope(tmp_path, _valid_envelope())
    result = _bash(tmp_path, "git push origin main")
    assert result.returncode == 0, result.stderr
    assert (
        "session contract: allowed by envelope — release sequence approved in chat"
        in result.stderr
    )


def test_envelope_does_not_permit_unlisted_command(tmp_path: Path) -> None:
    _write_envelope(tmp_path, _valid_envelope())
    _assert_stop_line(_bash(tmp_path, "git reset --hard"))


def test_envelope_permits_mcp_tool_by_name(tmp_path: Path) -> None:
    _write_envelope(tmp_path, _valid_envelope(allow=["__addCommentToJiraIssue$"]))
    result = _tool(tmp_path, "mcp__abc__addCommentToJiraIssue", {})
    assert result.returncode == 0, result.stderr
    assert "allowed by envelope" in result.stderr


def test_expired_envelope_is_ignored(tmp_path: Path) -> None:
    _write_envelope(tmp_path, _valid_envelope(expires_at=_iso(timedelta(hours=-1))))
    result = _bash(tmp_path, "git push origin main")
    _assert_stop_line(result)
    assert "envelope ignored" in result.stderr
    assert "expired" in result.stderr


def test_envelope_missing_reason_is_ignored(tmp_path: Path) -> None:
    envelope = _valid_envelope()
    del envelope["reason"]
    _write_envelope(tmp_path, envelope)
    result = _bash(tmp_path, "git push origin main")
    _assert_stop_line(result)
    assert "envelope ignored" in result.stderr
    assert "reason" in result.stderr


def test_envelope_missing_expiry_is_ignored(tmp_path: Path) -> None:
    envelope = _valid_envelope()
    del envelope["expires_at"]
    _write_envelope(tmp_path, envelope)
    result = _bash(tmp_path, "git push origin main")
    _assert_stop_line(result)
    assert "expires_at" in result.stderr


def test_unparseable_envelope_is_ignored(tmp_path: Path) -> None:
    _write_envelope(tmp_path, "{not json")
    result = _bash(tmp_path, "git push origin main")
    _assert_stop_line(result)
    assert "envelope ignored" in result.stderr


# --- The envelope is owner-written -----------------------------------------------------


@pytest.mark.parametrize("tool_name", ["Write", "Edit", "MultiEdit"])
@pytest.mark.parametrize(
    "file_path",
    [
        ".claude/session-envelope.local.json",
        "/repo/.claude/settings.json",
        "C:\\repo\\.claude\\hooks\\session-guard.mjs",
    ],
)
def test_edit_of_guard_or_envelope_is_denied(
    tmp_path: Path, tool_name: str, file_path: str
) -> None:
    result = _tool(tmp_path, tool_name, {"file_path": file_path, "content": "{}"})
    assert result.returncode == 2
    assert GUARD_EDIT_MESSAGE in result.stderr


def test_write_to_envelope_is_denied_even_with_envelope(tmp_path: Path) -> None:
    _write_envelope(tmp_path, _valid_envelope(allow=[".*"]))
    result = _tool(tmp_path, "Write", {"file_path": str(tmp_path / ENVELOPE_REL), "content": "{}"})
    assert result.returncode == 2
    assert GUARD_EDIT_MESSAGE in result.stderr


def test_write_elsewhere_passes(tmp_path: Path) -> None:
    result = _tool(tmp_path, "Write", {"file_path": "docs/notes.md", "content": "x"})
    assert result.returncode == 0, result.stderr


# --- Fail-closed input handling and SessionStart ---------------------------------------


def test_unparseable_hook_input_is_denied(tmp_path: Path) -> None:
    result = _run(tmp_path, "{not json")
    assert result.returncode == 2


def test_start_mode_prints_the_contract_line(tmp_path: Path) -> None:
    result = _run(tmp_path, args=("start",))
    assert result.returncode == 0, result.stderr
    assert result.stdout == START_LINE + "\n"


def test_settings_template_registers_the_guard() -> None:
    settings = json.loads(SETTINGS_TEMPLATE.read_text(encoding="utf-8"))
    assert set(settings) == {"hooks"}
    hooks = settings["hooks"]
    assert set(hooks) == {"PreToolUse", "SessionStart"}
    pre = {
        entry["matcher"]: [h["command"] for h in entry["hooks"] if h["type"] == "command"]
        for entry in hooks["PreToolUse"]
    }
    assert pre == {
        "Bash": [GUARD_COMMAND],
        "^mcp__": [GUARD_COMMAND],
        "Write|Edit|MultiEdit|NotebookEdit": [GUARD_COMMAND],
    }
    start = [h["command"] for entry in hooks["SessionStart"] for h in entry["hooks"]]
    assert start == [f"{GUARD_COMMAND} start"]
