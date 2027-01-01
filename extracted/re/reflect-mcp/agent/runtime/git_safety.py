# @scry.entry
# id: code.git-safety-gate~3f7aa44a
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:git-safety"
#   - "git-safety"
#   - "scope:runtime"
#   - "runtime"
#   - "topic:hooks"
#   - "hooks"
#   - "topic:stash-block"
#   - "stash-block"
# summary: >
#   Blocking function for dangerous git state-destructive commands:
#   git stash, checkout --, reset --hard, and clean. Designed to be
#   wired into hooks.py::can_use_tool (Bash branch). Pattern match only;
#   call gate_dangerous_git_state(cmd) and return its result if non-None.
#   Also: git stash block, git clean block, git reset hard block, git
#   checkout -- block, shared checkout protection, runtime state safety,
#   hooks.py gate, can_use_tool, is_dangerous_git_state_command,
#   reflection checkout guard, dec07 incident, 2026-12-07.
# rationale: >
#   Two git stash incidents on 2026-12-07 corrupted live runtime state
#   (flags, gate-logs, inbox). This module centralizes the detection
#   pattern so hooks.py can enforce it once can_use_tool runs (requires
#   removing the bare "Bash" from ~/.claude/settings.json allow list).
# applies: >
#   wiring git stash block into hooks.py, testing dangerous git pattern
#   matches, detecting git state-destructive commands before they run
# seeded_questions:
#   - "How do I block git stash in a wake?"
#   - "hook to prevent git stash in reflection"
#   - "git_safety gate function for hooks.py"
#   - "is_dangerous_git_state_command pattern"
# @scry.entry.end
"""Git safety gate for the shared reflection checkout.

Blocks Bash commands that can overwrite live runtime state in the
reflection working directory:

  - git stash       — stashed working-tree changes in /mnt/ext/reflection
                      on 2026-12-07 at 19:01Z (instance n=1) and again
                      at 06:35Z, bringing back deleted flag files and
                      roughly 1 700 lines of gate-log data. 7 tracks were
                      paused; 50+ inbox messages reappeared.
  - git checkout -- — force-overwrites working-tree files; nukes live state
  - git reset --hard — destructive working-tree reset
  - git clean        — removes untracked files (can remove live runtime dirs)
  - --autostash, and -c / git config setting rebase.autoStash or
    merge.autoStash to true — a stash git makes by itself; on 2026-12-18
    one pull put 151 uncommitted files back to their committed text for
    about six seconds (see the "Autostash" section below)

These are never appropriate in an autonomous wake acting on the main
reflection checkout. Wakes that need a clean test baseline should use
a git worktree:

  git worktree add agent/runtime/.sandbox-<id> -b <branch> origin/main

Wire this into hooks.py::can_use_tool (Bash branch) to enforce.

See: lesson.git-stash-shared-checkout-incident~<pending>
"""

from __future__ import annotations

import os
import re
import subprocess
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from claude_agent_sdk import PermissionResultDeny


# ---------------------------------------------------------------------------
# Pattern matching — dangerous git state-destructive commands
# ---------------------------------------------------------------------------
#
# git stash:        any invocation except list/show (push, pop, apply, drop,
#                   clear, store, branch are all blocked). list/show are
#                   read-only and explicitly exempted.
# git checkout:     -- <path> (force-resets specific paths) or bare . (restore
#                   all working-tree files in cwd).
# git reset --hard: destructive working-tree reset.
# git clean:        removes untracked files from the working tree.
# git restore:      restores working-tree files; blocked unless --staged is
#                   present (which only updates the index, not the working tree).
#
# Note: git reset --soft and git reset (--mixed, default) are allowed because
# they only move the HEAD/index without touching the working tree.
_GIT_DESTRUCTIVE_STATE_RE = re.compile(
    r"(?:"
    r"\bgit\b(?:\s+-\S+(?:\s+\S+)?)*\s+stash\b"           # git stash …
    r"|"
    r"\bgit\b.*?\s+checkout\s+(?:--\s|\.)"                 # git checkout -- <p> or .
    r"|"
    r"\bgit\b.*?\s+reset\s+--hard\b"                       # git reset --hard
    r"|"
    r"\bgit\b(?:\s+-\S+(?:\s+\S+)?)*\s+clean\b"           # git clean …
    r"|"
    r"\bgit\b(?:\s+-\S+(?:\s+\S+)?)*\s+restore\b"         # git restore …
    r")"
)

# Read-only stash variants — safe even in main checkouts.
_STASH_READONLY_RE = re.compile(
    r"\bgit\b.*\s+stash\s+(?:list|show)\b"
)

# git restore --staged only touches the index, not the working tree.
_RESTORE_STAGED_RE = re.compile(
    r"\bgit\b.*\s+restore\b.*\s--staged\b"
)

_DENY_MESSAGE = (
    "git state-destructive command blocked in main checkout.\n"
    "Blocked: git stash (not list/show), checkout -- / checkout ., "
    "reset --hard, clean, restore (without --staged).\n"
    "These can overwrite live runtime state (flags, gate-logs, inbox, "
    "followup) in the shared reflection checkout.\n"
    "Use a git worktree instead:\n"
    "  git worktree add agent/runtime/.sandbox-<id> -b <branch> origin/main\n"
    "See lesson.git-stash-shared-checkout-incident."
)

_WORKTREE_DENY_MESSAGE = (
    "{cmd!r}\n"
    "BLOCKED: git state-destructive command in main checkout.\n"
    "Repo path {path!r} is a main checkout, not a worktree.\n"
    "git stash, checkout -- / ., reset --hard, clean, and restore "
    "(without --staged) can overwrite live runtime state.\n"
    "Use a git worktree for this work:\n"
    "  git worktree add <wt-path>/<slug> -b reflect-worker/<slug> origin/main\n"
    "Or use bin/reflect-test-safe for a clean test baseline.\n"
    "See lesson.git-stash-shared-checkout-incident."
)


# ---------------------------------------------------------------------------
# Autostash — a git stash made by git itself (architect be278497, 2026-12-18)
# ---------------------------------------------------------------------------
#
# git pull --rebase --autostash, git rebase --autostash and git merge
# --autostash stash every uncommitted tracked file, do their work and apply
# the stash again; in between each of those files holds its committed text.
# So does a pull or rebase when rebase.autoStash or merge.autoStash is true.
#
# G1  --autostash on a git command, or -c rebase.autoStash / merge.autoStash
#     set to a true value (git -c with no "=value" also means true).
#     --no-autostash is not refused.
# G2  git config that sets rebase.autoStash or merge.autoStash to a true
#     value (with or without --global / --local, and the "set" subcommand).
#     Reading, unsetting or setting it false is not refused. G2 is refused
#     in every folder: the repository's config is shared by the main
#     checkout and every worktree, and --global writes ~/.gitconfig, which
#     the main checkout reads as well.
#
# Like the rest of the guard, these read the text of the command, so a
# command that only names the option in a string (a grep for it) is
# refused too.
#
# Git's config keys are case-insensitive; boolean true is true/yes/on or a
# non-zero integer.
_GIT_TRUE = r"(?:true|yes|on|0*[1-9]\d*)"
_AUTOSTASH_KEY = r"(?:rebase|merge)\.autostash"

_AUTOSTASH_OPTION_RE = re.compile(
    r"\bgit\b.*?(?<![\w-])--autostash(?![\w-])"                 # --autostash
    r"|"
    r"\bgit\b.*?\s-c\s*[\"']?" + _AUTOSTASH_KEY +               # -c key[=true]
    r"(?:=\s*[\"']?" + _GIT_TRUE + r"(?![\w.-])|(?=[\"']?(?:\s|$)))",
    re.IGNORECASE,
)

_AUTOSTASH_CONFIG_RE = re.compile(
    r"\bgit\b.*?\s+config\b(?:\s+set\b)?(?:\s+--\S+)*"          # git config [set] [--opts]
    r"\s+[\"']?" + _AUTOSTASH_KEY + r"[\"']?"                   # key
    r"(?:\s+--\S+)*\s+[\"']?" + _GIT_TRUE + r"(?![\w.-])",      # true value
    re.IGNORECASE,
)

_AUTOSTASH_WHY = (
    "--autostash, and rebase.autoStash / merge.autoStash set to true, make "
    "a git stash: every uncommitted tracked file holds its committed text "
    "until git applies the stash again.\n"
    "On 2026-12-18 at 00:37:11Z one git pull --rebase --autostash in "
    "/mnt/ext/reflection put 151 uncommitted tracked files back to their "
    "committed text for about six seconds, and two wakes were shown five "
    "channel posts twice.\n"
    "To take origin's commits, run this in place of the pull:\n"
    "  git fetch origin\n"
    "  git rev-list --count HEAD..origin/main\n"
    "  # 0: there is nothing to take\n"
    "  # otherwise:\n"
    "  git merge origin/main\n"
    "git merge leaves uncommitted files alone; when an incoming commit "
    "touches one of them it refuses and changes nothing.\n"
    "See lesson.git-stash-shared-checkout-incident."
)

# Templates for str.format(cmd=..., path=...); _AUTOSTASH_WHY has no braces.
_AUTOSTASH_DENY_MESSAGE = (
    "{cmd!r}\n"
    "BLOCKED: autostash in a main checkout.\n"
    "Repo path {path!r} is a main checkout, not a worktree.\n"
    + _AUTOSTASH_WHY
)

_AUTOSTASH_CONFIG_DENY_MESSAGE = (
    "{cmd!r}\n"
    "BLOCKED: git config that turns autostash on.\n"
    "It is refused in every folder: the repository's config is shared by "
    "the main checkout and every worktree, and --global writes "
    "~/.gitconfig, which the main checkout reads too. Every later "
    "git pull --rebase there would stash.\n"
    + _AUTOSTASH_WHY
)


def is_autostash_command(cmd: str) -> bool:
    """G1: True if `cmd` passes --autostash or -c <rebase|merge>.autoStash=true."""
    return bool(_AUTOSTASH_OPTION_RE.search(cmd))


def is_autostash_config_command(cmd: str) -> bool:
    """G2: True if `cmd` is a git config that sets an autoStash key to true."""
    return bool(_AUTOSTASH_CONFIG_RE.search(cmd))


def gate_dangerous_git_state(cmd: str) -> "PermissionResultDeny | None":
    """Return a PermissionResultDeny if `cmd` is a dangerous git command.

    Designed to be called from hooks.py::can_use_tool inside the Bash
    branch, before other gate checks.

    Returns None if the command is safe (no match).
    """
    if not is_dangerous_git_state_command(cmd):
        return None
    message = _DENY_MESSAGE
    if is_autostash_command(cmd) or is_autostash_config_command(cmd):
        message = "git autostash blocked in main checkout.\n" + _AUTOSTASH_WHY
    # Lazy import to avoid hard-dependency when tested standalone.
    try:
        from claude_agent_sdk import PermissionResultDeny
    except ImportError:  # test environments without the SDK
        raise RuntimeError(message) from None
    return PermissionResultDeny(message=message, interrupt=False)


def is_dangerous_git_state_command(cmd: str) -> bool:
    """Return True if `cmd` matches a dangerous git state-destructive pattern.

    Accounts for safe exemptions:
      - git stash list / git stash show  (read-only)
      - git restore --staged             (index-only, doesn't touch working tree)

    The autostash rules G1 and G2 are checked first, so an exempt command
    earlier in the same line (git stash list && git pull --autostash) does
    not let them through.

    Use this in tests (no SDK dependency).
    """
    if is_autostash_command(cmd) or is_autostash_config_command(cmd):
        return True
    if not _GIT_DESTRUCTIVE_STATE_RE.search(cmd):
        return False
    if _STASH_READONLY_RE.search(cmd):
        return False
    if _RESTORE_STAGED_RE.search(cmd):
        return False
    return True


# ---------------------------------------------------------------------------
# Worktree detection — used by the PreToolUse hook
# ---------------------------------------------------------------------------


def is_main_checkout(path: str) -> bool | None:
    """Return True if *path* is inside a main git checkout (not a worktree).

    Uses ``git rev-parse --git-dir`` to determine the git directory:
    - Main checkout: returns ``.git`` (relative) — no ``/worktrees/`` segment.
    - Linked worktree: returns an absolute path containing ``/worktrees/``.

    Returns ``None`` when the check cannot be performed (not a git repo,
    timeout, missing git binary). The caller must treat ``None`` as "unknown"
    and allow the command through (fail-safe).
    """
    try:
        result = subprocess.run(
            ["git", "-C", path, "rev-parse", "--git-dir"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode != 0:
            return None  # not a git repo; can't determine
        git_dir = result.stdout.strip()
        # Worktrees: absolute path with /worktrees/<name> in the git-dir.
        # Main checkouts: ".git" (relative) or absolute path ending in ".git".
        return "/worktrees/" not in git_dir
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return None  # fail safe: unknown → allow


def extract_repo_paths(cmd: str, cwd: str) -> list[str]:
    """Return candidate git working-directory paths from a Bash command.

    Collects (in order of precedence):
      1. Any ``git -C <path>`` arguments — explicit git directory overrides.
      2. Any ``cd <path>`` prefixes in compound commands — the shell cwd that
         git would inherit.
      3. ``cwd`` as a fallback when no path hint is found in the command.

    Relative paths are resolved against *cwd*.
    """
    paths: list[str] = []

    # git -C <path>: scan for -C flags before the git subcommand.
    for m in re.finditer(r"\s-C\s+([^\s;|&]+)", cmd):
        p = m.group(1).strip("'\"")
        if not os.path.isabs(p):
            p = os.path.join(cwd, p)
        paths.append(os.path.normpath(p))

    # cd <path> in compound commands (cd /path && git ...).
    for m in re.finditer(r"\bcd\s+([^\s;|&]+)", cmd):
        p = m.group(1).strip("'\"")
        if not os.path.isabs(p):
            p = os.path.join(cwd, p)
        paths.append(os.path.normpath(p))

    # Fallback to cwd when no explicit path hint found.
    if not paths:
        paths.append(os.path.normpath(cwd))

    return paths
