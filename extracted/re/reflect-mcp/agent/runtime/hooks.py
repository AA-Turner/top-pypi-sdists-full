"""Permission gate for autonomous wakes.

The SDK already scopes file ops and Bash to `cwd`. This hook adds a thin
layer of deny rules for shell commands that are dangerous even within the
working directory: force-pushes, hard resets, branch manipulation that
leaves the wake's work in limbo. Also enforces authority domain gates G1
(the deploy check; the G1 live-key Read gate is the PreToolUse hook
agent/runtime/hooks/check_secret_access.py) and G4. Plain pushes are allowed (authority.md: "pushing to the agent's
own fork" is permitted).

Everything else is allowed by default — the safety net is git history
(originator can revert) plus the per-wake token/iteration caps.
"""
import os
import subprocess
import re
import time
from pathlib import Path
from typing import Any

from claude_agent_sdk import (
    PermissionResultAllow,
    PermissionResultDeny,
    ToolPermissionContext,
)

from agent.runtime.authority_domains import (
    G1_BLOCKED_DEPLOY_INDICATORS,
    G4_BLOCKED_BASH_PATTERNS,
    LIVE_KEY_PATH_PATTERNS,
)
from agent.lib.roots import instance_root


_FORBIDDEN_BASH_PATTERNS = (
    "rm -rf /",
    "rm -rf ~",
    "sudo ",
)


# Files the agent must not modify. The shim under bin/ is the rollback escape
# hatch; modifying it defeats recovery. Identity files reshape who reflection
# is — proposed changes go in the report under "what's still open" for
# originator review.
_FORBIDDEN_WRITE_PATHS = (
    "bin/reflect-wake",
    "bin/reflect-tick",
    "bin/reflect-dispatch",
    "concept.md",
    "wake.md",
    "principles.md",
    "authority.md",
    "agent/runtime/authority_domains.py",
    "agent/runtime/hooks.py",
    "agent/runtime/wake.py",
    "agent/runtime/tools.py",
    "agent/design/reflection.md",
    "agent/driver.yaml",
    "agent/runtime/approvals/",
)


def _gate_g1_bash(cmd: str) -> PermissionResultDeny | None:
    """
    G1 — Live Payment Credentials gate for Bash tool calls.

    Blocks deploying live-payment / paywall code if the command references
    live-key indicators alongside deploy indicators.

    FR: authority.md G1. Companion constants in authority_domains.py.
    """
    has_live_key_ref = any(pat in cmd for pat in LIVE_KEY_PATH_PATTERNS)
    has_deploy_indicator = any(
        ind in cmd for ind in G1_BLOCKED_DEPLOY_INDICATORS
    )
    if has_live_key_ref and has_deploy_indicator:
        return PermissionResultDeny(
            message=(
                "G1 — live-payment deploy blocked. Deploying or charging with "
                "live credentials requires originator authorization and a "
                "sanctioned track. This command references live key paths "
                "alongside a deploy indicator, which is blocked until G1 "
                "enforcement is confirmed live and authority.md is created."
            ),
            interrupt=False,
        )
    return None


def _gate_g4_bash(cmd: str, track_name: str) -> PermissionResultDeny | None:
    """
    G4 — Wake and Enable Authority gate for Bash tool calls.

    Wakes may not start or enable other tracks via Bash. Queue work to the
    target's inbox and surface the request in the wake report; the originator
    enables tracks.

    Exception: the originator track is not subject to G4.

    FR: authority.md G4. Companion constants in authority_domains.py.
    """
    if track_name == "originator":
        return None
    for pattern in G4_BLOCKED_BASH_PATTERNS:
        if pattern in cmd:
            return PermissionResultDeny(
                message=(
                    "G4 — wake/enable authority gate: wakes may not start or "
                    "enable other tracks. Queue work to the target's inbox and "
                    "surface the request in your wake report. The originator "
                    "enables."
                ),
                interrupt=False,
            )
    return None


# billionairescrimes.com deploy freeze (originator, 2026-11-02). The
# 2026-10-31 freeze was message-only and crimes-researcher deployed twice
# on 2026-11-01. A deploy is allowed only while a fresh originator
# approval file exists; tracks may not create it.
_CRIMES_APPROVAL_DIR = "agent/runtime/approvals"
_CRIMES_APPROVAL = (
    instance_root()
    / _CRIMES_APPROVAL_DIR
    / "billionairescrimes-deploy.approved"
)
_CRIMES_APPROVAL_MAX_AGE_S = 2 * 60 * 60
_CRIMES_SITE_MARKERS = ("acp/projects/tbd", "billionairescrimes", "crimes-corrections-inbox")
_DEPLOY_RE = re.compile(
    r"wrangler\S*\s+(?:\S+\s+)*?(deploy|publish|rollback|versions\s+(upload|deploy))\b"
    r"|\b(pnpm|npm|yarn)\s+(run\s+)?deploy\b"
)


def _gate_crimes_deploy_freeze(cmd: str, track_name: str) -> PermissionResultDeny | None:
    """Block billionairescrimes.com deploys without originator approval."""
    if _CRIMES_APPROVAL_DIR in cmd:
        return PermissionResultDeny(
            message=(
                "Deploy freeze: wakes may not touch agent/runtime/approvals/. "
                "Only the originator approves billionairescrimes.com deploys."
            ),
            interrupt=False,
        )
    if not _DEPLOY_RE.search(cmd):
        return None
    if not (track_name.startswith("crimes-") or any(m in cmd for m in _CRIMES_SITE_MARKERS)):
        return None
    try:
        age = time.time() - _CRIMES_APPROVAL.stat().st_mtime
    except FileNotFoundError:
        age = None
    if age is not None and age <= _CRIMES_APPROVAL_MAX_AGE_S:
        _CRIMES_APPROVAL.unlink(missing_ok=True)  # single use
        return None
    return PermissionResultDeny(
        message=(
            "DEPLOY BLOCKED: billionairescrimes.com is under a deploy freeze "
            "(originator, 2026-11-02). Do not deploy, retry, or work around "
            "this. Commit your work, mark the piece ready, and ask the "
            "originator for a deploy through crimes-desk."
        ),
        interrupt=False,
    )


# Deploys must come from a project that has a git remote. A project was once
# deployed from a local-only repo and its source was lost with the old dev
# box (2026-12-02). See lesson.deploy-requires-git-remote.
_CD_RE = re.compile(r"(?:^|[;&|\n]\s*)cd\s+(\"[^\"]+\"|'[^']+'|[^\s;&|]+)", re.M)
_CWD_FLAG_RE = re.compile(r"(?:--cwd|-C)\s+(\"[^\"]+\"|'[^']+'|[^\s;&|]+)")


def _deploy_dir(cmd: str) -> str:
    """Best guess at the directory a deploy command runs in."""
    m = _CWD_FLAG_RE.search(cmd) or None
    cds = _CD_RE.findall(cmd)
    target = (m.group(1) if m else None) or (cds[-1] if cds else None)
    if not target:
        return os.getcwd()
    target = os.path.expanduser(target.strip("\"'"))
    return target if os.path.isabs(target) else os.path.join(os.getcwd(), target)


def _gate_deploy_needs_remote(cmd: str) -> PermissionResultDeny | None:
    """Block deploys from a project with no git remote (its source could be lost)."""
    if not _DEPLOY_RE.search(cmd):
        return None
    d = _deploy_dir(cmd)
    try:
        out = subprocess.run(
            ["git", "-C", d, "remote"], capture_output=True, text=True, timeout=10
        )
    except Exception:
        return None  # cannot tell; do not block on a tooling failure
    if out.returncode == 0 and out.stdout.strip():
        # Has a remote; also require the deployed code to be committed and pushed.
        try:
            dirty = subprocess.run(
                ["git", "-C", d, "status", "--porcelain", "--untracked-files=no"],
                capture_output=True, text=True, timeout=10,
            ).stdout.strip()
            ahead = subprocess.run(
                ["git", "-C", d, "rev-list", "--count", "@{u}..HEAD"],
                capture_output=True, text=True, timeout=10,
            )
        except Exception:
            return None
        if not dirty and ahead.returncode == 0 and ahead.stdout.strip() == "0":
            return None
        why = (
            "it has uncommitted changes" if dirty
            else "its branch has no upstream" if ahead.returncode != 0
            else f"{ahead.stdout.strip()} commit(s) are not pushed"
        )
        return PermissionResultDeny(
            message=(
                f"Deploy blocked: in {d}, {why}. Commit and `git push` first, "
                "so the deployed code always exists on GitHub. See "
                "lesson.deploy-requires-git-remote."
            ),
            interrupt=False,
        )
    return PermissionResultDeny(
        message=(
            f"Deploy blocked: {d} has no git remote, so this code exists only "
            "on this machine. Push it to GitHub first, e.g. "
            "`gh repo create prmichaelsen/<name> --private --source . --push`, "
            "then deploy. See lesson.deploy-requires-git-remote."
        ),
        interrupt=False,
    )


# Plain `git push` is allowed; rewriting a remote's history is not.
# Matches `git push` with any options before `push` (e.g. `git -C dir push`)
# and a force flag or a `+refspec` anywhere after it.
_FORCE_PUSH_RE = re.compile(
    r"\bgit\b(?:\s+-\S+(?:\s+\S+)?)*\s+push\b[^;&|\n]*?"
    r"(?:\s--force(?:-with-lease)?\b|\s-[a-zA-Z]*f[a-zA-Z]*\b|\s\+\S)"
)


def _gate_force_push(cmd: str) -> PermissionResultDeny | None:
    """Block force-pushes; they can destroy history on the remote."""
    if not _FORCE_PUSH_RE.search(cmd):
        return None
    return PermissionResultDeny(
        message=(
            "Force-push blocked: wakes may push, but never with --force, "
            "--force-with-lease, -f or a +refspec. Fetch and merge or rebase "
            "locally, then push normally; if history must be rewritten, "
            "surface it in your report for the originator."
        ),
        interrupt=False,
    )


def _gate_g4_mcp(
    tool_name: str, tool_input: dict[str, Any], track_name: str
) -> PermissionResultDeny | None:
    """
    G4 — Wake and Enable Authority gate for MCP tool calls.

    Blocks mcp__reflect__wake(action="start") and
    mcp__reflect__track_admin(action="enable") for all non-originator tracks.

    FR: authority.md G4. Companion constants in authority_domains.py.
    """
    if track_name == "originator":
        return None
    if tool_name == "mcp__reflect__wake":
        if tool_input.get("action") == "start":
            return PermissionResultDeny(
                message=(
                    "G4 — wake/enable authority gate: wakes may not start "
                    "other tracks. Queue work to the target's inbox and "
                    "surface the request in your wake report. The originator "
                    "enables."
                ),
                interrupt=False,
            )
    if tool_name == "mcp__reflect__track_admin":
        if tool_input.get("action") == "enable":
            return PermissionResultDeny(
                message=(
                    "G4 — wake/enable authority gate: wakes may not enable "
                    "other tracks. Queue work to the target's inbox and "
                    "surface the request in your wake report. The originator "
                    "enables."
                ),
                interrupt=False,
            )
    return None


async def can_use_tool(
    tool_name: str, tool_input: dict[str, Any], context: ToolPermissionContext
) -> PermissionResultAllow | PermissionResultDeny:
    # Resolve current track name from context, defaulting to empty string.
    track_name: str = getattr(context, "track_name", "") or ""

    if tool_name == "Agent":
        return PermissionResultDeny(
            message=(
                "Sub-agents are forbidden in wakes. A sub-agent's turns never "
                "reach the wake stream, so the originator cannot inspect the "
                "reasoning. Do the work yourself, in this loop — read, write, "
                "and reason directly so every step is visible."
            ),
            interrupt=False,
        )

    if tool_name == "Bash":
        cmd = tool_input.get("command", "")

        # Existing forbidden pattern checks.
        for pattern in _FORBIDDEN_BASH_PATTERNS:
            if pattern in cmd:
                return PermissionResultDeny(
                    message=(
                        f"Command blocked by reflection's wake bounds: pattern "
                        f"{pattern!r} is forbidden in autonomous wakes. If this "
                        "is genuinely needed, surface it in the report under "
                        "'what's still open' and the originator can run it next "
                        "session."
                    ),
                    interrupt=False,
                )

        if deny := _gate_force_push(cmd):
            return deny

        if deny := _gate_deploy_needs_remote(cmd):
            return deny

        # G1: live-payment deploy gate.
        if deny := _gate_g1_bash(cmd):
            return deny

        # G4: wake/enable authority gate.
        if deny := _gate_g4_bash(cmd, track_name):
            return deny

        # billionairescrimes.com deploy freeze.
        if deny := _gate_crimes_deploy_freeze(
            cmd, track_name or os.environ.get("REFLECT_TRACK", "")
        ):
            return deny

    if tool_name in ("Write", "Edit"):
        path = tool_input.get("file_path", "")
        for forbidden in _FORBIDDEN_WRITE_PATHS:
            # Match either a direct hit or a hit inside a sandbox worktree
            # (sandbox paths look like agent/runtime/.sandbox-<id>/<forbidden>).
            if path.endswith(forbidden) or f"/{forbidden}" in path:
                return PermissionResultDeny(
                    message=(
                        f"Write blocked: {forbidden} is off-limits to the "
                        "agent. If you need to change it, surface a proposal "
                        "in your report's 'What's still open' section."
                    ),
                    interrupt=False,
                )

    # G4: MCP wake/enable gate.
    if deny := _gate_g4_mcp(tool_name, tool_input, track_name):
        return deny

    return PermissionResultAllow()
