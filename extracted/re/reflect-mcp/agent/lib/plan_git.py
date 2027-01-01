# @scry.entry
# id: code.plan-design-pin-git~2bab1243
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:plan", "plan", "topic:design-pin", "design-pin", "topic:git", "git", "scope:substrate", "kind:code", "code"]
# summary: >
#   The git side of a plan's pin: find_pin returns the last commit that
#   changed a design file and the file's path in the repository, and
#   refuses with design_not_committed when the file is untracked or has
#   uncommitted changes; pin_matches says whether the file in the working
#   tree is still that commit's copy; pinned_url builds the
#   /fs/<path>?rev=<commit> link. Also: design_commit, design_path, pin,
#   design_not_committed, design_not_pinned, pinned design link, plan
#   accept pin, git log -1 design file.
# rationale: >
#   A built directive says which version of the design it was sent from
#   (plan design 4.1, 5.3). The version must be a commit the dashboard can
#   open, so the pin is only written when the file equals that commit.
# applies: accepting or dispatching a plan, checking a plan send, building the pinned design link
# seeded_questions:
#   - "How is a plan's design pin found?"
#   - "Why was plan accept refused with design_not_committed?"
#   - "design_commit design_path pin git"
# @scry.entry.end
"""The pin of a plan's design: a commit and a path (design 4.1)."""
from __future__ import annotations

import subprocess
from pathlib import Path

GIT_TIMEOUT_S = 15


class PinError(Exception):
    """The design has no commit a directive can point at."""

    code = "design_not_committed"


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args],
                          capture_output=True, text=True,
                          timeout=GIT_TIMEOUT_S)


def find_pin(root: str | Path, design_file: str | Path) -> dict:
    """``{"design_commit": <full hash>, "design_path": <path in the
    repository>}`` for a design file whose working copy is identical to
    its last commit. Raises ``PinError`` when the file is not tracked or
    has changes that are not committed."""
    root, f = Path(root), Path(design_file)
    try:
        rel = f.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        raise PinError(f"{f} is not under the project root") from None
    try:
        ls = _git(root, "ls-files", "--full-name", "--error-unmatch", "--",
                  rel)
        if ls.returncode != 0 or not ls.stdout.strip():
            raise PinError(f"{rel} is not tracked by git; commit it first")
        path = ls.stdout.strip().splitlines()[0]
        if _git(root, "diff", "--quiet", "HEAD", "--", rel).returncode != 0:
            raise PinError(f"{rel} has changes that are not committed; "
                           "commit it first")
        log = _git(root, "log", "-1", "--format=%H", "--", rel)
    except (OSError, subprocess.SubprocessError) as exc:
        raise PinError(f"git could not read {rel}: {exc}") from None
    commit = log.stdout.strip()
    if log.returncode != 0 or len(commit) != 40:
        raise PinError(f"{rel} has no commit")
    return {"design_commit": commit, "design_path": path}


def last_change(root: str | Path, design_file: str | Path):
    """When the design document last changed, as an aware UTC datetime:
    the time of its last commit, or the working file's modification time
    while the file differs from that commit or is not tracked. None when
    neither can be read (design 5.4 step 3, the unsent alarm)."""
    from datetime import datetime, timezone
    root, f = Path(root), Path(design_file)
    try:
        pin = find_pin(root, f)
    except PinError:
        try:
            return datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc)
        except OSError:
            return None
    try:
        cp = _git(root, "show", "-s", "--format=%ct", pin["design_commit"])
        return datetime.fromtimestamp(int(cp.stdout.strip()),
                                      tz=timezone.utc)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def pin_matches(root: str | Path, pin: dict) -> bool:
    """True when the design file in the working tree is identical to the
    copy in the pin's commit."""
    commit, path = pin.get("design_commit"), pin.get("design_path")
    if not commit or not path:
        return False
    try:
        cp = _git(Path(root), "diff", "--quiet", str(commit), "--",
                  f":(top){path}")
    except (OSError, subprocess.SubprocessError):
        return False
    return cp.returncode == 0


def pinned_url(dash: str, pin: dict) -> str:
    """The dashboard link that opens the design as it was in the pin's
    commit (design 8.3, unit P18)."""
    return f"{dash}/fs/{pin['design_path']}?rev={pin['design_commit']}"
