# <!-- @scry.entry
# id: code.wake-code-stamp~c79dfa54
# kind: code
# status: active
# weight: 0.75
# tags:
#   - "topic:code-instance-split"
#   - "code-instance-split"
#   - "topic:wake-provenance"
#   - "wake-provenance"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Records which code ran a wake: stamp.json beside the transcript
#   (install id, full code commit, dirty flag, code commit at wake end,
#   instance commit, version, wake.md commit) and one footer comment on
#   each report the wake wrote. Also: CS15, wake stamp, report footer,
#   reflect_code_commit, reflect_code_dirty, Wake-Install trailer,
#   split design 18.3.
# rationale: >
#   After the code split an instance commit says nothing about the code,
#   and reports are the only copy of the link that a git clone carries.
# applies: >
#   finding which code commit ran a wake, reading stamp.json or a report
#   footer, changing what a wake records about itself
# seeded_questions:
#   - "Which code commit ran this wake?"
#   - "What is the <!-- wake: rfx- --> line at the end of a report?"
#   - "stamp.json wake dirty flag"
# @scry.entry.end -->
"""Which code ran a wake (design.reflect-code-instance-split, 18.3).

Every function is for the wake supervisor: none raises, because a missing
stamp must not stop a wake.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from agent.lib import install_id, wake_ref
from agent.lib.roots import code_root

STAMP_NAME = "stamp.json"
FOOTER_START = "<!-- wake: "

# The code, as git pathspecs.  `:(glob)` keeps `*` inside one folder, or the
# tracks' scripts would count.  Records under agent/ change all the time
# while code and instance are one folder, so `agent` whole would always
# read as dirty.
CODE_PATHS = (
    "agent/__init__.py", "agent/lib", "agent/cli", "agent/mcp", "agent/dashboard",
    ":(glob)agent/runtime/*.py", "agent/runtime/benchmark/*.py", "agent/runtime/cost_aggregator",
    "agent/runtime/cost_estimator", "agent/runtime/deliverable", "agent/runtime/hooks",
    "agent/runtime/lib", "agent/runtime/scripts", "agent/bin", "bin",
)


def _git(root: Path, *args: str) -> str | None:
    """stdout of a git command in *root*, or None.  A wheel install has no
    .git of its own, and git would answer for a repo around site-packages."""
    if not (root / ".git").exists():
        return None
    try:
        done = subprocess.run(["git", "-C", str(root), *args],
                              capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def code_commit(code: Path | None = None) -> str | None:
    """The code repo's HEAD, 40 characters."""
    return _git(code or code_root(), "rev-parse", "HEAD") or None


def _dirty(code: Path) -> bool | None:
    out = _git(code, "status", "--porcelain", "--untracked-files=no", "--", *CODE_PATHS)
    return None if out is None else bool(out)


def _install(instance: Path) -> str | None:
    try:
        return (install_id.read_install(instance) or {}).get("install_id")
    except install_id.InstallError:
        return None


def _write(wake_dir: Path, stamp: dict) -> None:
    tmp = wake_dir / f"{STAMP_NAME}.tmp"
    tmp.write_text(json.dumps(stamp, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, wake_dir / STAMP_NAME)


def start(instance: Path, wake_dir: Path, *, instance_commit: str | None,
          version: str, wake_md_git_sha: str, code: Path | None = None) -> dict:
    """Write stamp.json at wake start and return it."""
    code = code or code_root()
    commit = code_commit(code)
    stamp = {
        "install_id": _install(instance),
        "reflect_code_commit": commit,
        "reflect_code_dirty": _dirty(code),
        "reflect_code_commit_end": None,
        "instance_commit": (instance_commit or "")[:9] or None,
        "reflect_version": version,
        "wake_md_git_sha": wake_md_git_sha,
    }
    try:
        _write(wake_dir, stamp)
    except OSError as exc:
        print(f"⚠️  wake stamp not written (non-fatal): {exc}")
    return stamp


def reports_written(track_dir: Path, wake_dir: Path, files: list[str],
                    started_at: float, ended_at: float,
                    shared: bool) -> list[Path]:
    """The reports this wake wrote.

    *files* are the paths its Write and Edit calls named.  A report written
    by a shell command is found by its time in the track's reports/ folder.
    *shared* says another instance of the track ran meanwhile; then a file
    counts only when this wake's transcript redirects into its name, so a
    sibling's report does not get this wake's footer.
    """
    found = {Path(f) for f in files
             if f.endswith(".md") and Path(f).parent.name == "reports"}
    reports = track_dir / "reports"
    recent = []
    if reports.is_dir():
        for path in reports.glob("*.md"):
            try:
                if started_at - 1 <= path.stat().st_mtime <= ended_at + 1:
                    recent.append(path)
            except OSError:
                continue
    if recent and shared:
        try:
            text = (wake_dir / "transcript.jsonl").read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        recent = [p for p in recent if _redirected(text, p.name)]
    return sorted(p for p in found.union(recent) if p.is_file())


def _redirected(transcript: str, name: str) -> bool:
    at = transcript.find(name)
    while at != -1:
        # `> path/name`, `>> path/name` or `tee path/name` just before it.
        before = transcript[max(0, at - 160):at]
        cut = max(before.rfind(">"), before.rfind("tee "))
        if cut != -1 and " " not in before[cut + 1:].removeprefix("ee ").strip():
            return True
        at = transcript.find(name, at + 1)
    return False


def another_instance_ran(wakes_track_dir: Path, wake: str, started_at: float) -> bool:
    """True when a wake of this track other than *wake* wrote since *started_at*."""
    try:
        for other in wakes_track_dir.iterdir():
            if other.name == wake:
                continue
            transcript = other / "transcript.jsonl"
            if transcript.is_file() and transcript.stat().st_mtime >= started_at:
                return True
    except OSError:
        return True  # cannot tell: take the careful rule
    return False


def add_footer(report: Path, footer: str) -> bool:
    """Append *footer* unless the report already has a wake footer."""
    try:
        text = report.read_text(encoding="utf-8")
        if any(line.startswith(FOOTER_START) for line in text.splitlines()[-5:]):
            return False
        with report.open("a", encoding="utf-8") as out:
            out.write(("" if text.endswith("\n") else "\n") + f"\n{footer}\n")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"⚠️  wake footer not added to {report} (non-fatal): {exc}")
        return False
    return True


def finish(wake_dir: Path, stamp: dict, *, wake: str, track_dir: Path,
           files: list[str], started_at: float, ended_at: float,
           code: Path | None = None) -> list[Path]:
    """At wake end: record the end commit and footer the wake's reports."""
    stamp["reflect_code_commit_end"] = code_commit(code or code_root())
    try:
        _write(wake_dir, stamp)
    except OSError as exc:
        print(f"⚠️  wake stamp not completed (non-fatal): {exc}")
    commit = stamp.get("reflect_code_commit")
    try:
        ref = wake_ref.write(stamp.get("install_id"), wake)
    except (ValueError, TypeError):
        return []
    if not commit:
        return []
    shared = another_instance_ran(wake_dir.parent, wake, started_at)
    footer = f"{FOOTER_START}{ref} code: {commit[:12]} -->"
    return [report for report in
            reports_written(track_dir, wake_dir, files, started_at, ended_at, shared)
            if add_footer(report, footer)]
