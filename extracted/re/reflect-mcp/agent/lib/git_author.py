# @scry.entry
# id: code.git-author-policy~b3f7a0a8
# kind: code
# status: active
# weight: 0.9
# tags: ["topic:git", "git", "scope:runtime", "runtime", "topic:authorship", "authorship"]
# summary: >
#   Per-repo git commit authorship resolver for reflect wakes (v0.8.8).
#   Mode read in the reflect.env order (agent/lib/reflect_env.py): process
#   environment, project reflect.env, agent/runtime/reflect.env. Key:
#   REFLECT_AUTHOR_MODE. Four modes — naming:
#   X-coauthor = X IS the coauthor (secondary). originator-coauthor (default):
#   track primary, originator Co-authored-by. track-only: track sole author.
#   track-coauthor: originator primary (from git config), track Co-authored-by.
#   originator-only: originator sole author, track invisible. Originator identity
#   comes from the repo's git config; in the two originator-is-author modes a repo
#   with no identity gets the one in the reflect instance folder's git config
#   (fallback_identity). Nothing is guessed. wire_git_shim()
#   sets REFLECT_REAL_GIT and puts the code root's agent/bin on a wake's
#   PATH. Also: git author policy, is_git_shim,
#   Author identity unknown, no user.email,
#   per-repo author, reflect.env REFLECT_AUTHOR_MODE, track-only, track-coauthor,
#   originator-coauthor, originator-only, shim, PATH prepend, REFLECT_REAL_GIT.
# rationale: >
#   Each product repo can opt into the authorship model that fits via a
#   reflect.env at the repo root. The shim intercepts git calls because the
#   wake's process-wide env override can't vary per-repo.
# applies: >
#   understanding how reflect changes commit authorship, debugging wrong
#   author on commits, setting per-repo authorship mode, adding new mode
# seeded_questions:
#   - "How does reflect switch commit author per repo?"
#   - "git author mode track-only track-coauthor originator-coauthor originator-only"
#   - "REFLECT_AUTHOR_MODE reflect.env"
#   - "agent/bin/git shim"
#   - "set reflect.env REFLECT_AUTHOR_MODE"
#   - "four author modes reflect"
#   - "originator identity from git config"
#   - "repo with no user.email, which identity does a wake commit use?"
#   - "fallback_identity instance folder git config"
# @scry.entry.end
"""Per-repo git commit authorship resolver.

Public API:
  resolve_repo_path(args)                   -> Path | None (from -C flag or cwd)
  resolve_author_mode(repo_path, global_env_path)
                                            -> canonical mode string
  fallback_identity(real_git, args, env, home)
                                            -> GIT_AUTHOR_*/GIT_COMMITTER_* to add
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Optional

from agent.lib import reflect_env, roots

# Key looked up in reflect.env files.
_ENV_KEY = "REFLECT_AUTHOR_MODE"

# Canonical v0.8.8 mode names.
_CANONICAL_MODES = frozenset((
    "track-only",
    "track-coauthor",
    "originator-coauthor",
    "originator-only",
))

# Backward-compat aliases.
_ALIASES: dict[str, str] = {
    "track":      "track-only",
    "coauthor":   "track-coauthor",
    "originator": "track-coauthor",
}


def is_git_shim(path: str) -> bool:
    """True when the file at *path* is a reflect git shim."""
    try:
        with open(path, "rb") as fh:
            return b"reflect git shim" in fh.read(256)
    except OSError:
        return False


def wire_git_shim(environ) -> None:
    """Put the git shim on a wake's PATH.

    The shim is code, so it comes from the code root.  REFLECT_REAL_GIT is
    found first and skips any shim already on PATH (a wake started from
    inside another wake, or a worktree's agent/bin): recording a shim made
    every git call recurse (2026-12-13 fork bomb, load 450).
    """
    path = environ.get("PATH", "")
    real = "/usr/bin/git"
    for folder in path.split(os.pathsep):
        candidate = os.path.join(folder, "git")
        if (folder and os.path.isfile(candidate)
                and os.access(candidate, os.X_OK) and not is_git_shim(candidate)):
            real = candidate
            break
    environ["REFLECT_REAL_GIT"] = real
    shim_dir = str(roots.code_root() / "agent" / "bin")
    if shim_dir not in path.split(os.pathsep):
        environ["PATH"] = f"{shim_dir}{os.pathsep}{path}"


def resolve_repo_path(args: list[str]) -> Optional[Path]:
    """Derive the working directory from git args (handles -C <path>).

    Returns the resolved absolute path, or None if it can't be found.
    """
    for i, arg in enumerate(args):
        if arg == "-C" and i + 1 < len(args):
            p = Path(args[i + 1]).resolve()
            return p if p.is_dir() else None
        if arg.startswith("-C="):
            p = Path(arg[3:]).resolve()
            return p if p.is_dir() else None
    return Path.cwd()


def _normalise(raw: str) -> Optional[str]:
    """Map a raw env value to a canonical mode, or None if unrecognised."""
    s = raw.strip().lower()
    if s in _CANONICAL_MODES:
        return s
    return _ALIASES.get(s)


def read_reflect_env_key(
    key: str,
    repo_path: Optional[Path] = None,
    global_env_path: Optional[Path] = None,
) -> Optional[str]:
    """Read KEY in the one precedence order (agent/lib/reflect_env.py):
    the process environment, then <repo_root>/reflect.env, then
    global_env_path. None when unset.
    """
    return reflect_env.get(key, repo_path, global_env_path)


def resolve_author_mode(
    repo_path: Optional[Path],
    global_env_path: Optional[Path] = None,
) -> str:
    """Resolve author mode for the current git command.

    The first valid REFLECT_AUTHOR_MODE in the one precedence order
    (process environment, <repo_root>/reflect.env, global_env_path),
    else 'originator-coauthor'.

    Returns one of: 'originator-coauthor', 'track-only',
                    'track-coauthor', 'originator-only'.
    """
    for raw in reflect_env.candidates(_ENV_KEY, repo_path, global_env_path):
        mode = _normalise(raw)
        if mode is not None:
            return mode
    return "originator-coauthor"


# git's own options, written before the subcommand, that change which config
# it reads.
_LEADING_WITH_VALUE = ("-C", "-c", "--git-dir", "--work-tree", "--namespace",
                       "--config-env")

# Variables that point git at a repository or add config for one command. They
# are dropped when the instance folder's own identity is read.
_REPO_ENV = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_CONFIG",
             "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT")

_IDENTITY_KEYS = r"^(user|author|committer)\.(name|email)$"


def config_options(args: list[str]) -> list[str]:
    """The leading options of a git command line that affect config lookup."""
    out: list[str] = []
    i = 0
    while i < len(args) and args[i].startswith("-"):
        arg = args[i]
        if arg in _LEADING_WITH_VALUE:
            out.extend(args[i:i + 2])
            i += 2
            continue
        if arg == "--bare" or arg.split("=", 1)[0] in _LEADING_WITH_VALUE:
            out.append(arg)
        i += 1
    return out


def _identity_config(
    real_git: str, options: list[str], env: dict[str, str]
) -> Optional[dict[str, str]]:
    """The identity keys git config holds, or None if it could not be read."""
    try:
        result = subprocess.run(
            [real_git, *options, "config", "--null", "--get-regexp",
             _IDENTITY_KEYS],
            capture_output=True, text=True, errors="replace", env=env,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode not in (0, 1):  # 1: no such key
        return None
    found: dict[str, str] = {}
    for entry in result.stdout.split("\0"):
        key, _, value = entry.partition("\n")
        if value:
            found[key] = value  # the last one wins, as in git
    return found


def fallback_identity(
    real_git: str,
    args: list[str],
    env: dict[str, str],
    home: Path,
) -> dict[str, str]:
    """Identity variables for a command in a repo that configures none.

    Used when the originator is the author, so git config must supply them.
    A field the repo's config (local, global or includeIf) already has is left
    to git. A missing field comes from the git config of `home`, the reflect
    instance folder. Empty when `home` has no identity either: git then fails
    with its own message, and no identity is made up.
    """
    have = _identity_config(real_git, config_options(args), env)
    if have is None:
        return {}
    missing = [
        (f"GIT_{role.upper()}_{field.upper()}", field)
        for role in ("author", "committer")
        for field in ("name", "email")
        if not (have.get(f"{role}.{field}") or have.get(f"user.{field}"))
    ]
    if not missing:
        return {}
    clean = {k: v for k, v in env.items() if k not in _REPO_ENV}
    source = _identity_config(real_git, ["-C", str(home)], clean)
    if not source or not (source.get("user.name") and source.get("user.email")):
        return {}
    return {var: source[f"user.{field}"] for var, field in missing}
