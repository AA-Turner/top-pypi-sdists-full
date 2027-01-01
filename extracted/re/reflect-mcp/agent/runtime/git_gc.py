# @scry.entry
# id: code.git-gc-step~07cdc767
# kind: code
# status: active
# weight: 0.8
# tags: ["scope:runtime", "runtime", "topic:git", "git", "topic:gc", "gc",
#        "topic:dispatch", "dispatch", "topic:free-space", "free-space",
#        "git-gc"]
# summary: >
#   The hourly git housekeeping step. The dispatcher calls
#   start_if_due(root) on each live tick; once an hour per repository it
#   counts the loose objects and, when they reach half of gc.auto
#   (3,350 by default) or a gc.log is in the way, starts one detached
#   `git gc` with git's own expiry defaults (nothing younger than two
#   weeks is pruned), then deletes the gc.log files of the repository
#   and its worktrees. A full gc puts unreachable objects in a cruft
#   pack; git's own `gc --auto` leaves them loose and then stops with
#   "too many unreachable loose objects". gc.auto=0 turns the step off.
#   Run a round by hand: python -m agent.runtime.git_gc. Output:
#   /tmp/reflect-git-gc.log. Also: git gc, git gc --auto, gc.log,
#   loose objects, cruft pack, prune, repack, git maintenance, auto gc
#   stopped, "run 'git prune' to remove them", worktree gc.log.
# rationale: >
#   Every land rebases, so this repository makes a few thousand
#   unreachable objects a day. Auto gc cannot clear them, wrote gc.log
#   and stopped, and wakes saw the warning on every commit.
# applies: >
#   seeing "too many unreachable loose objects" or a gc.log, changing
#   when git gc runs on the box, asking what may prune git objects,
#   debugging a background git gc process
# seeded_questions:
#   - "Why does git say there are too many unreachable loose objects?"
#   - "What runs git gc on the shared checkout?"
#   - "git gc.log keeps coming back auto gc stopped"
#   - "How do I run the git gc step by hand?"
# @scry.entry.end
"""The hourly git housekeeping step.

    python -m agent.runtime.git_gc [--root R]

Git's own ``gc --auto`` packs only reachable loose objects unless there
are too many packs. Unreachable objects younger than two weeks stay
loose, and once enough of them pile up it warns, writes ``gc.log`` and
skips its work.  A plain ``git gc`` moves them into a cruft pack, where
they keep their age and are pruned when git's default expiry passes.
This step runs that before auto gc would give up.  It passes no prune or
reflog option, so git's defaults decide what may be removed.
"""
from __future__ import annotations

import fcntl
import subprocess
import sys
import time
from pathlib import Path

from agent.lib import roots

CHECK_INTERVAL_SECONDS = 60 * 60
# git's default for gc.auto; a round starts at half of it, so auto gc is
# not reached between two hourly checks.
DEFAULT_GC_AUTO = 6700
STATE_DIR = "reflect-gc"      # inside the git common directory
DISPATCH_LOG = "/tmp/reflect-git-gc.log"
_HEX = "0123456789abcdef"


def _git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(root), *args],
                       capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def common_dir(root: Path) -> Path | None:
    text = _git(root, "rev-parse", "--path-format=absolute",
                "--git-common-dir")
    return Path(text) if text else None


def loose_limit(root: Path) -> int:
    """Half of the repository's gc.auto; 0 when auto gc is turned off."""
    text = _git(root, "config", "--type=int", "--get", "gc.auto")
    auto = int(text) if text else DEFAULT_GC_AUTO
    return max(auto // 2, 1) if auto > 0 else 0


def loose_count(common: Path) -> int:
    total = 0
    for a in _HEX:
        for b in _HEX:
            try:
                total += sum(1 for p in (common / "objects" / (a + b)).iterdir()
                             if not p.name.startswith("tmp_"))
            except OSError:
                continue
    return total


def gc_logs(common: Path) -> list[Path]:
    """gc.log is per worktree: the common one and each linked one."""
    found = [common / "gc.log", *common.glob("worktrees/*/gc.log")]
    return [p for p in found if p.is_file()]


def repos(root: Path) -> list[Path]:
    """The instance's repository, and the code's when they are two
    folders.  The code's is taken only for the box's own instance (the
    one the pointer file names), so a run on a scratch root never
    reaches it."""
    root = Path(root).resolve()
    out = [root]
    code = roots.code_root()
    pointed = roots._from_pointer()
    if code != root and (code / ".git").exists() \
            and pointed is not None and pointed[0] == root:
        out.append(code)
    return out


def due(root: Path, now: float | None = None) -> bool:
    """True when this hour's check of the repository has not run and it
    finds work.  Records that it ran."""
    common = common_dir(root)
    if common is None:
        return False
    now = time.time() if now is None else now
    stamp = common / STATE_DIR / "checked"
    try:
        if now - stamp.stat().st_mtime < CHECK_INTERVAL_SECONDS:
            return False
    except OSError:
        pass
    stamp.parent.mkdir(exist_ok=True)
    stamp.touch()
    limit = loose_limit(root)
    if not limit:
        return False
    return loose_count(common) >= limit or bool(gc_logs(common))


def run_round(root: Path) -> int:
    """One ``git gc``, then drop the gc.log files it has made obsolete."""
    common = common_dir(root)
    limit = loose_limit(root)
    if common is None or not limit:
        return 0
    (common / STATE_DIR).mkdir(exist_ok=True)
    with open(common / STATE_DIR / "lock", "a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return 0
        before = loose_count(common)
        began = time.time()
        r = subprocess.run(
            ["nice", "-n", "10", "git", "-C", str(root),
             "-c", "pack.threads=2", "gc", "--quiet"])
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if r.returncode != 0:
            print(f"[git-gc] {stamp} {root}: git gc exited {r.returncode}; "
                  "gc.log files left", flush=True)
            return r.returncode
        after = loose_count(common)
        removed = 0
        if after < limit:
            for log in gc_logs(common):
                log.unlink(missing_ok=True)
                removed += 1
        print(f"[git-gc] {stamp} {root}: loose objects {before} -> {after}, "
              f"gc.log files removed {removed}, "
              f"{time.time() - began:.0f} s", flush=True)
    return 0


def start_if_due(root: Path, now: float | None = None) -> bool:
    """Start a detached round for each repository that needs one.
    Returns at once and never raises."""
    started = False
    try:
        for repo in repos(root):
            if not due(repo, now):
                continue
            with open(DISPATCH_LOG, "a") as log_fd:
                subprocess.Popen(
                    [sys.executable, "-m", "agent.runtime.git_gc",
                     "--root", str(repo)],
                    cwd=str(roots.code_root()), start_new_session=True,
                    stdin=subprocess.DEVNULL, stdout=log_fd, stderr=log_fd)
            started = True
    except Exception as exc:  # noqa: BLE001
        print(f"[git-gc] start error: {exc}", file=sys.stderr)
    return started


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(
        prog="python -m agent.runtime.git_gc",
        description="Run git gc on the project's repository now.")
    parser.add_argument("--root", default=None,
                        help="repository (default: the reflect project root "
                             "and the code's repository)")
    args = parser.parse_args(argv)
    if args.root:
        return run_round(Path(args.root))
    return max(run_round(r) for r in repos(roots.instance_root()))


if __name__ == "__main__":
    sys.exit(main())
