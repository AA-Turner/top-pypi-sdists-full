# <!-- @scry.entry
# id: code.bin-script-roots~c5c0a65d
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:code-instance-split", "code-instance-split", "topic:bin-scripts", "bin-scripts"]
# summary: >
#   Which code repo and which instance a script in bin/ acts on:
#   REFLECT_CODE_ROOT and REFLECT_INSTANCE_ROOT, both defaulting to the
#   folder above bin/ (the main checkout when that folder is a linked
#   worktree). records_root adds, for a script in a code repo that holds
#   no instance: find the instance as agent/lib/roots.py does.
#   instance_of and instance_or_exit are the same order for a script that
#   names no repo.  WORKTREE_ROOT_DEFAULT is the worktree root. Also:
#   script_roots, main_checkout, records_root, CS5, CS19, CS21,
#   reflect-land, reflect-worktree, reflect-suite-run, reflect-publish,
#   reflect-dash-restart, reflect-stop, reflect-doc-home,
#   REFLECT_WORKTREE_ROOT, /mnt/ext/worktrees.
# rationale: >
#   A copy of a landing script run from a worktree must still lock and
#   merge the shared checkout.
# applies: writing a bin script that needs a root, pointing a bin script at a scratch repo
# seeded_questions:
#   - "Which repo does bin/reflect-land act on?"
#   - "REFLECT_CODE_ROOT REFLECT_INSTANCE_ROOT defaults"
#   - "Where do reflect-land and reflect-worktree write records from a code repo?"
#   - "reflect-dash-restart reflect-publish find the instance from a plain terminal"
# @scry.entry.end -->
"""The code root and instance root of a script in ``bin/``.

Standard library only: the scripts run under the system Python.  The bash
scripts repeat the same two rules inline.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from agent.lib import roots

# Where work-item worktrees and the suite run's worktree live on this box.
# This is the one place it is written; REFLECT_WORKTREE_ROOT names another.
WORKTREE_ROOT_DEFAULT = "/mnt/ext/worktrees"


def main_checkout(folder: Path) -> Path:
    """*folder*, or the main checkout when *folder* is a linked worktree."""
    dot_git = folder / ".git"
    try:
        if not dot_git.is_file():
            return folder
        text = dot_git.read_text().strip()
        if not text.startswith("gitdir:"):
            return folder
        git_dir = Path(text[len("gitdir:"):].strip())
        if not git_dir.is_absolute():
            git_dir = folder / git_dir
        common = Path((git_dir / "commondir").read_text().strip())
    except OSError:
        return folder
    if not common.is_absolute():
        common = git_dir / common
    return common.resolve().parent


def script_roots(script: str | Path) -> tuple[Path, Path]:
    """(code root, instance root) for the script at *script*, in ``bin/``."""
    above = Path(script).resolve().parents[1]
    code = os.environ.get("REFLECT_CODE_ROOT", "").strip()
    code_root = Path(code) if code else main_checkout(above)
    instance = os.environ.get("REFLECT_INSTANCE_ROOT", "").strip()
    return code_root, Path(instance) if instance else code_root


def records_root(script: str | Path, repo: str | Path) -> Path:
    """Where the records of the code repo *repo* go, for the script at *script*.

    REFLECT_INSTANCE_ROOT, else *repo*.  When *repo* is the checkout the
    script is in and that checkout holds no instance (a code repo after
    the split), the instance is found as ``agent.lib.roots`` finds it,
    and ``roots.NoInstanceRoot`` is raised when there is none.  A *repo*
    a caller or a test names keeps its records itself.
    """
    named = os.environ.get("REFLECT_INSTANCE_ROOT", "").strip()
    if named:
        return Path(named)
    repo = Path(repo)
    own = main_checkout(Path(script).resolve().parents[1])
    if repo.resolve() != own.resolve() or roots.is_instance(own):
        return repo
    return roots.instance_root()


def instance_of(script: str | Path) -> Path:
    """The instance of the script at *script*, for one that names no repo.

    REFLECT_INSTANCE_ROOT, else the folder above ``bin/`` (its main
    checkout when that is a linked worktree) when it is an instance, else
    as ``agent.lib.roots`` finds one.  Raises ``roots.NoInstanceRoot``.
    """
    return records_root(script, main_checkout(Path(script).resolve().parents[1]))


def instance_or_exit(script: str | Path) -> Path:
    """``instance_of``, or exit 1 with the reason before anything is written."""
    try:
        return instance_of(script)
    except roots.NoInstanceRoot as exc:
        sys.exit(f"{Path(script).name}: {exc}")
