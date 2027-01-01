#!/usr/bin/env python3
# @scry.entry
# id: code.hook-check-git-state~9b0972fd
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
#   - "topic:claude-code-hooks"
#   - "claude-code-hooks"
#   - "topic:pretooluse"
#   - "pretooluse"
# summary: >
#   Claude Code PreToolUse hook that blocks git state-destructive commands
#   (stash, checkout --, checkout ., reset --hard, clean, restore without
#   --staged, --autostash, -c rebase.autoStash=true) when the target repo
#   is a main checkout. Allows the same commands in linked git worktrees.
#   A git config that sets rebase.autoStash or merge.autoStash to true is
#   refused everywhere. Registered in .claude/settings.json.
#   Reuses patterns and helpers from agent/runtime/git_safety.py.
#   Also: git stash block, main checkout guard, worktree allow,
#   PreToolUse hook, Bash hook, settings.json hook, claude code hook,
#   check_git_state, git safety hook.
# rationale: >
#   PreToolUse hooks run even when Bash is in the allow list, making this
#   the enforcement mechanism that works without touching hooks.py or
#   removing Bash from ~/.claude/settings.json.
# applies: >
#   registering a Claude Code hook for git safety, debugging git command
#   blocks, understanding why git stash was refused
# seeded_questions:
#   - "How is git stash blocked in main checkouts?"
#   - "Claude Code PreToolUse hook for git safety"
#   - "Why was my git command blocked?"
#   - "check_git_state.py hook"
# @scry.entry.end
"""Claude Code PreToolUse hook: block git state-destructive commands in main
checkouts, allow in linked worktrees.

Registered in .claude/settings.json as a PreToolUse hook for the Bash tool.
Receives a JSON payload on stdin from Claude Code; exits 0 to allow or 2 to
block.

Protected commands (in main checkouts only):
  - git stash (all subcommands except list and show)
  - git checkout -- <paths>  /  git checkout .
  - git reset --hard
  - git clean
  - git restore (without --staged)
  - --autostash on any git command, and -c rebase.autoStash /
    merge.autoStash set to true (a stash git makes by itself)

Refused in every folder, worktree or not:
  - git config that sets rebase.autoStash or merge.autoStash to true;
    the repository config and ~/.gitconfig are read by the main checkout

A "main checkout" is any git repo whose ``git rev-parse --git-dir`` does not
contain /worktrees/ in the returned path.  Linked worktrees (created by
``git worktree add``) have git-dirs like
/path/to/repo/.git/worktrees/<name> and are allowed through.

Reuses patterns and helpers from agent.runtime.git_safety so there is a
single source of truth for the pattern definitions.
"""
from __future__ import annotations

import json
import os
import sys

# ---------------------------------------------------------------------------
# Bootstrap: add project root to sys.path so git_safety import works when
# the hook runs as a standalone subprocess from any working directory.
# ---------------------------------------------------------------------------
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))   # .../agent/runtime/hooks
_PROJECT_ROOT = os.path.abspath(
    os.path.join(_THIS_DIR, "..", "..", "..")              # three levels up
)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from agent.runtime.git_safety import (  # noqa: E402
    extract_repo_paths,
    is_autostash_command,
    is_autostash_config_command,
    is_dangerous_git_state_command,
    is_main_checkout,
    _AUTOSTASH_CONFIG_DENY_MESSAGE,
    _AUTOSTASH_DENY_MESSAGE,
    _WORKTREE_DENY_MESSAGE,
)


def _read_input() -> dict:
    """Parse the JSON payload Claude Code sends on stdin."""
    try:
        return json.loads(sys.stdin.read())
    except (json.JSONDecodeError, OSError):
        return {}


def main() -> None:
    payload = _read_input()

    # Extract the bash command from the tool input.
    tool_input = payload.get("tool_input", {})
    cmd = tool_input.get("command", "")
    if not cmd:
        sys.exit(0)  # no command → allow

    # Fast path: pattern check before any subprocess call.
    if not is_dangerous_git_state_command(cmd):
        sys.exit(0)  # safe command → allow

    # G2: a git config that turns autostash on is refused in every folder.
    # The repository's config is shared by the main checkout and every
    # worktree, and --global writes ~/.gitconfig, which it reads too.
    if is_autostash_config_command(cmd):
        print(_AUTOSTASH_CONFIG_DENY_MESSAGE.format(cmd=cmd), file=sys.stderr)
        sys.exit(2)

    # G1 (--autostash) gets its own message: a worktree is the wrong
    # advice for a pull; git fetch + git merge is the right one.
    template = (
        _AUTOSTASH_DENY_MESSAGE if is_autostash_command(cmd)
        else _WORKTREE_DENY_MESSAGE
    )

    # Determine the effective git working directory candidates.
    cwd = os.getcwd()
    candidates = extract_repo_paths(cmd, cwd)

    # Block if ANY candidate resolves to a main checkout.
    for path in candidates:
        result = is_main_checkout(path)
        if result is True:
            msg = template.format(cmd=cmd, path=path)
            print(msg, file=sys.stderr)  # Claude Code reads stderr on exit 2
            sys.exit(2)
        # result is False (worktree) or None (not a git repo) → keep checking

    # All candidates were worktrees or non-repos → allow.
    sys.exit(0)


if __name__ == "__main__":
    main()
