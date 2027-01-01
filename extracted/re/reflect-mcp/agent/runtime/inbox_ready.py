# <!-- @scry.entry
# id: code.inbox-ready~0ddd71d9
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "scope:runtime"
#   - "runtime"
#   - "topic:inbox"
#   - "inbox"
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:routing"
#   - "routing"
#   - "unfinished-inbox-file"
#   - "empty-inbox-file"
# summary: >
#   One rule for "is this inbox file finished?", asked by every reader of
#   an inbox: the dispatcher's routing pass and planning pass
#   (dispatch.py), the BOOT inbox sweep and the backlog counts (wake.py),
#   the wake-fire signal (agent/lib/tick.py) and reflect doctor. An empty
#   .md file is unfinished for as long as it is empty. A file that opens
#   a frontmatter block (`---`) and has not closed it is unfinished for
#   QUIET_SECS (120 s) after its last change, then it is delivered as it
#   is. A non-empty file with no frontmatter at all is finished: such
#   hand-written messages exist and are delivered at once, as before. An
#   empty file older than STALE_SECS (600 s) is written once to the
#   track's tick log and listed by reflect doctor. Also: unfinished_reason, is_unfinished,
#   ready_md_files, has_ready_md, stale_unfinished, note_stale_unfinished,
#   0-byte inbox file, create-then-fill, two-step write, directive
#   arrived with no body, message delivered twice, half-written message.
# rationale: >
#   On 2026-12-17 a control session created an inbox file empty and wrote
#   its body 30 seconds later. The dispatcher routed the empty file within
#   the minute, and the wake that got it had a subject and no directive.
#   Seven places read an inbox; one module answers for all of them so
#   they cannot disagree about which files exist.
# applies: >
#   changing how inbox files are routed or consumed, adding a new reader
#   of an inbox directory, debugging a message that was not delivered,
#   debugging an empty followup, counting backlog or wake signal
# seeded_questions:
#   - "Why was my inbox file not routed?"
#   - "Why did a wake get a directive with no body?"
#   - "empty inbox file not delivered"
#   - "unfinished inbox file tick log"
#   - "Is a file without frontmatter delivered?"
#   - "How long is a half-written frontmatter block held?"
# @scry.entry.end -->
"""Which inbox files are finished and may be delivered.

A sender should write a message with one atomic write (`reflect track
send`, or a temp file renamed into place). A sender that creates the
file first and fills it later leaves, for a moment, a file that is not
the message yet. Every reader of an inbox asks this module, so such a
file is not routed, consumed, planned, or counted as signal or backlog
until it is finished.

The rule (`unfinished_reason`):

- An empty file (0 bytes, or whitespace only) is unfinished for as long
  as it is empty. There is nothing to deliver.
- A file that opens a frontmatter block (a `---` first line) and has
  no closing `---` line yet is unfinished while it changed in the last
  QUIET_SECS. After that it is delivered as it is, so a hand-written
  file with a broken block is late, not lost.
- Any other file is finished. That includes a non-empty file with no
  frontmatter at all: 30 of the 2,369 messages consumed in the 30 days
  before 2026-12-17 were written by hand without one, and nothing in
  such a file tells a finished note from a half-written one. Holding
  them would delay every one to guard against a case not yet seen.

Pure filesystem reads, except `note_stale_unfinished`, which appends to
a log and keeps a small state file so each stale file is logged once.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

# A file with an opened, unclosed frontmatter block is held this long
# after its last change, then delivered as it is.
QUIET_SECS = 120
# An unfinished file this old is reported (tick log once, reflect doctor).
STALE_SECS = 600

_READ_CAP = 262_144  # bytes read to look for the frontmatter block

EMPTY = "empty"
OPEN_FRONTMATTER = "frontmatter not closed"


def has_complete_frontmatter(text: str) -> bool:
    """True if `text` starts with `---` and a later line is `---`."""
    lines = text.lstrip("\ufeff").lstrip().splitlines()
    if not lines or lines[0].strip() != "---":
        return False
    return any(line.strip() == "---" for line in lines[1:])


def unfinished_reason(path: Path, now: float | None = None) -> str | None:
    """Why `path` must not be delivered yet, or None when it is finished.

    A file that cannot be read is reported as finished: the caller's own
    error handling decides what to do with it, as before this rule.
    """
    try:
        st = path.stat()
    except OSError:
        return None
    if st.st_size == 0:
        return EMPTY
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read(_READ_CAP)
    except OSError:
        return None
    if not text.strip():
        return EMPTY
    lines = text.lstrip("\ufeff").lstrip().splitlines()
    if lines[0].strip() != "---":
        return None  # no frontmatter at all: a hand-written message
    if has_complete_frontmatter(text):
        return None
    if now is None:
        now = time.time()
    if abs(now - st.st_mtime) >= QUIET_SECS:
        return None  # quiet long enough: deliver as it is
    return OPEN_FRONTMATTER


def is_unfinished(path: Path, now: float | None = None) -> bool:
    return unfinished_reason(path, now) is not None


def _md_files(directory: Path) -> list[Path]:
    """Direct, non-hidden regular `*.md` children of `directory`, sorted."""
    try:
        names = sorted(os.listdir(directory))
    except OSError:
        return []
    out: list[Path] = []
    for name in names:
        if name.startswith(".") or not name.endswith(".md"):
            continue
        p = directory / name
        if p.is_file():
            out.append(p)
    return out


def ready_md_files(directory: Path, now: float | None = None) -> list[Path]:
    """Finished `*.md` messages directly in `directory`, sorted by name."""
    return [p for p in _md_files(directory) if not is_unfinished(p, now)]


def has_ready_md(directory: Path, now: float | None = None) -> bool:
    """True if `directory` holds at least one finished `*.md` message."""
    return any(not is_unfinished(p, now) for p in _md_files(directory))


def inbox_dirs(track_dir: Path) -> list[Path]:
    """Every directory of `track_dir` that holds undelivered mail."""
    inbox = track_dir / "inbox"
    dirs = [inbox, inbox / ".routing-n0", inbox / ".routing-hold"]
    instances = track_dir / ".instances"
    try:
        nums = sorted(
            int(d) for d in os.listdir(instances)
            if d.isdigit() and (instances / d).is_dir()
        )
    except OSError:
        nums = []
    dirs.extend(instances / str(n) / "inbox" for n in nums)
    return [d for d in dirs if d.is_dir()]


def stale_unfinished(
    track_dir: Path, now: float | None = None, min_age: float = STALE_SECS
) -> list[tuple[Path, str, int]]:
    """(path, reason, age_seconds) for unfinished files at least `min_age` old."""
    if now is None:
        now = time.time()
    out: list[tuple[Path, str, int]] = []
    for d in inbox_dirs(track_dir):
        for p in _md_files(d):
            reason = unfinished_reason(p, now)
            if reason is None:
                continue
            try:
                age = int(now - p.stat().st_mtime)
            except OSError:
                continue
            if age >= min_age:
                out.append((p, reason, age))
    return out


def stale_log_line(track: str, track_dir: Path, path: Path, reason: str, age: int) -> str:
    try:
        shown = path.relative_to(track_dir)
    except ValueError:
        shown = path
    return (
        f"[{track}] unfinished inbox file not delivered: {shown} "
        f"({reason}, unchanged for {age // 60} min). Write the message with "
        f"`reflect track send` or one atomic write; delete the file if it "
        f"is a leftover."
    )


def note_stale_unfinished(
    track_dir: Path,
    log_path: Path,
    state_path: Path,
    now: float | None = None,
) -> list[str]:
    """Append one line to `log_path` per newly stale unfinished file.

    `state_path` remembers which (file, mtime) pairs were logged, so a
    file is logged once and again only if it changes and goes stale
    again. Returns the lines written. Never raises.
    """
    try:
        stale = stale_unfinished(track_dir, now)
        try:
            seen = json.loads(state_path.read_text(encoding="utf-8"))
            if not isinstance(seen, dict):
                seen = {}
        except (OSError, ValueError):
            seen = {}
        if not stale and not seen:
            return []
        current: dict[str, int] = {}
        lines: list[str] = []
        for path, reason, age in stale:
            try:
                mtime_ns = path.stat().st_mtime_ns
            except OSError:
                continue
            key = str(path)
            current[key] = mtime_ns
            if seen.get(key) != mtime_ns:
                lines.append(
                    stale_log_line(track_dir.name, track_dir, path, reason, age)
                )
        if lines:
            with open(log_path, "a", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
        if current != seen:
            if current:
                tmp = state_path.with_name(state_path.name + f".tmp.{os.getpid()}")
                tmp.write_text(json.dumps(current), encoding="utf-8")
                os.replace(tmp, state_path)
            else:
                state_path.unlink(missing_ok=True)
        return lines
    except Exception:  # noqa: BLE001 - a notice must never break a tick
        return []
