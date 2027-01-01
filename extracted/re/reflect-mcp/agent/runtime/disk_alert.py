# @scry.entry
# id: code.dispatch-disk-alert~68c6e8ab
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:dispatcher"
#   - "dispatcher"
#   - "topic:disk-space"
#   - "disk-space"
#   - "topic:originator-alert"
#   - "originator-alert"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   The dispatcher's disk message (unit WT4 of
#   design.worktree-lifecycle-and-free-space~cce2e594 section 9.2,
#   architect request 9dd71f01). On every live tick the dispatcher reads
#   each real mounted filesystem (the list of
#   agent/dashboard/insights_disk.read_filesystems: no tmpfs, devtmpfs,
#   squashfs, overlay, pseudo filesystem or /boot). The used share of a
#   filesystem is the higher of its bytes used and its inodes used, each
#   as df prints it (rounded up to a whole percent). When that share
#   goes above 85, and again above 95, the originator gets one message
#   in agent/runtime/tracks/originator/inbox/ with both shares, the free
#   MB and the free inodes. No second message for a filesystem and
#   threshold until its share has been read under the threshold less 5
#   points (80, 90). A first reading already above a threshold gives one
#   message, for the highest threshold passed, and so does any reading
#   that passes both at once (rule M6). A filesystem that reports no
#   inode count (vfat: f_files is 0) is read by its bytes alone and its
#   message says so (rule M7). State is
#   agent/runtime/state/disk-alert.json (gitignored), rewritten on each
#   check with the last readings. Also: disk full alert, No space left
#   on device, df Use%, df -i IUse%, inode exhaustion, 85% 95%
#   thresholds, hysteresis, re-arm, disk_alert.run, read_shares, decide,
#   dispatch.disk-check log line, _disk_alert_step.
# rationale: >
#   On 2026-12-17 /mnt/ext filled up and wakes failed with "No space
#   left on device" before anything had told the originator, who is the
#   only one who can grow a volume. The Insights page shows the numbers
#   to someone who opens it; this sends a message when nobody is
#   looking, from the dispatcher, so it works with no wake running and
#   the dashboard down.
# applies: changing the disk thresholds, changing which filesystems
#   are checked, debugging a missing or repeated disk message, reading
#   disk-alert.json, adding another dispatcher alert to the originator
# seeded_questions:
#   - "How does the originator learn that a disk is filling?"
#   - "Why did the disk message not repeat?"
#   - "Where is the state of the disk alert kept?"
#   - "disk alert 85 95 threshold dispatcher"
#   - "disk-alert.json"
#   - "inodes used share df -i dispatcher"
# @scry.entry.end
"""The dispatcher's disk message: one message to the originator when a
filesystem passes 85% used, and one when it passes 95%.

``run(root)`` is the whole step. It is called by
``agent.runtime.dispatch._disk_alert_step`` on every live tick.
"""
from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

# Percent used above which a message is sent, lowest first.
THRESHOLDS = (85, 95)
# A threshold sends again only after a reading under it by this much.
REARM_POINTS = 5
STATE_REL = Path("agent") / "runtime" / "state" / "disk-alert.json"
INBOX_REL = Path("agent") / "runtime" / "tracks" / "originator" / "inbox"
_MB = 1024 * 1024


@dataclass(frozen=True)
class Reading:
    """One filesystem as read at one tick."""

    mount: str
    bytes_pct: int
    # None when the filesystem reports no inode count (rule M7).
    inodes_pct: int | None
    free_mb: int
    size_mb: int
    free_inodes: int

    @property
    def share(self) -> int:
        """The used share compared with the thresholds: the higher of
        bytes and inodes (rule M2), or the bytes share alone for a
        filesystem with no inode count (rule M7)."""
        return max(self.bytes_pct, self.inodes_pct or 0)


def df_pct(used: int, avail: int) -> int:
    """Percent used as df prints it: used / (used + available), rounded
    up to a whole percent. 0 when the filesystem counts neither (a
    filesystem with no inode count has used and available both 0)."""
    total = used + avail
    if total <= 0 or used <= 0:
        return 0
    return -(-used * 100 // total)


def read_shares(mounts_path: str = "/proc/mounts", statvfs=os.statvfs) -> list[Reading]:
    """Read every real mounted filesystem (rule M1).

    Which filesystems are real is decided in one place for the Insights
    page and for this message: ``insights_disk.read_filesystems``.
    """
    from agent.dashboard.insights_disk import read_filesystems  # noqa: PLC0415

    out: list[Reading] = []
    for fs in read_filesystems(mounts_path, statvfs):
        try:
            st = statvfs(fs["mount"])
        except OSError:
            continue
        # A vfat filesystem gives a total of 0 inodes; df -i prints "-".
        counts_inodes = st.f_files > 0
        out.append(Reading(
            mount=fs["mount"],
            bytes_pct=df_pct(fs["used"], fs["avail"]),
            inodes_pct=df_pct(st.f_files - st.f_ffree, st.f_favail) if counts_inodes else None,
            free_mb=fs["avail"] // _MB,
            size_mb=fs["size"] // _MB,
            free_inodes=st.f_favail,
        ))
    return out


def decide(alerted: list[int], share: int) -> tuple[list[int], int | None]:
    """Rules M3, M4 and M6 for one filesystem and one reading: at most
    one message, for the highest threshold passed.

    ``alerted`` holds the thresholds a message has been sent for and
    that have not been read under their re-arm point since. Returns the
    new list and the threshold to send a message for, or None.
    """
    held = [t for t in alerted if share >= t - REARM_POINTS]
    passed = [t for t in THRESHOLDS if share > t and t not in held]
    if not passed:
        return held, None
    top = max(passed)
    # One message, for the highest threshold passed. The lower ones the
    # share is also above are marked with it, so they send nothing.
    return sorted(set(held) | {t for t in THRESHOLDS if t <= top}), top


def _load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def _slug(mount: str) -> str:
    return "-".join(p for p in mount.split("/") if p) or "root"


def subject_of(r: Reading) -> str:
    if (r.inodes_pct or 0) > r.bytes_pct:
        return (f"Disk: {r.mount} has {r.inodes_pct}% of its inodes used "
                f"({r.free_inodes:,} inodes free)")
    return f"Disk: {r.mount} is {r.bytes_pct}% used ({r.free_mb:,} MB free)"


def message_of(r: Reading, threshold: int, at: datetime, msg_id: str) -> str:
    """The whole inbox file for one message, frontmatter and body."""
    read_at = at.strftime("%Y-%m-%dT%H:%M:%SZ")
    rearm = threshold - REARM_POINTS
    higher = [t for t in THRESHOLDS if t > threshold]
    if r.inodes_pct is None:
        summary = (
            f"{r.mount} has passed {threshold}% used: {r.bytes_pct}% of "
            f"its space is used, with {r.free_mb:,} MB free. It reports "
            f"no inode count. Only you can grow a volume."
        )
        inode_line = "- Inodes: this filesystem does not report an inode count\n"
        compared = (
            f"This filesystem reports no inode count, so the share the "
            f"dispatcher compares with a threshold is its space used, "
            f"as `df` prints it: {r.share}%.\n\n"
        )
    else:
        summary = (
            f"{r.mount} has passed {threshold}% used: {r.bytes_pct}% of "
            f"its space and {r.inodes_pct}% of its inodes are used, with "
            f"{r.free_mb:,} MB and {r.free_inodes:,} inodes free. Only "
            f"you can grow a volume."
        )
        inode_line = (
            f"- Inodes used: {r.inodes_pct}% ({r.free_inodes:,} inodes "
            f"free)\n"
        )
        compared = (
            f"The share the dispatcher compares with a threshold is the "
            f"higher of the two percentages above, as `df` and `df -i` "
            f"print them. Here it is {r.share}%.\n\n"
        )
    body = (
        f"# {r.mount} has passed {threshold}% used\n\n"
        f"The dispatcher read the filesystem mounted at `{r.mount}` at "
        f"{read_at}.\n\n"
        f"- Space used: {r.bytes_pct}% ({r.free_mb:,} MB free of "
        f"{r.size_mb:,} MB)\n"
        f"{inode_line}"
        f"- Threshold passed: {threshold}%\n\n"
        f"{compared}"
        f"The dispatcher sends this message once. It sends it again "
        f"for `{r.mount}` only after it has read the filesystem under "
        f"{rearm}% used and the filesystem then passes {threshold}% "
        f"again.\n"
    )
    if higher:
        body += (
            f"It sends one more message if `{r.mount}` passes "
            f"{higher[0]}% used.\n"
        )
    return (
        f"---\n"
        f"from: supervisor\n"
        f"to: originator\n"
        f"at: {at.strftime('%Y-%m-%dT%H-%M-%SZ')}\n"
        f"kind: report\n"
        f"schema_version: 1\n"
        f"id: {msg_id}\n"
        f"subject: {json.dumps(subject_of(r))}\n"
        f"summary: {json.dumps(summary)}\n"
        f"---\n\n"
        f"{body}"
    )


def run(root: Path, *, read=None, now: datetime | None = None) -> str:
    """Make the check once: read, decide, send, save the state.

    Returns one line for the dispatcher's log. Raises what the read
    raises; the caller keeps that from stopping the tick. A message
    that cannot be written leaves its threshold unmarked, so the next
    tick tries again.
    """
    root = Path(root)
    at = now or datetime.now(timezone.utc)
    readings = (read or read_shares)()
    state_path = root / STATE_REL
    state = _load(state_path)
    known = state.get("filesystems")
    known = known if isinstance(known, dict) else {}
    filesystems: dict[str, dict] = {}
    sent: list[str] = []
    for r in readings:
        before = known.get(r.mount)
        prev = [int(t) for t in (before or {}).get("alerted", []) if int(t) in THRESHOLDS]
        alerted, threshold = decide(prev, r.share)
        if threshold is not None:
            msg_id = str(uuid.uuid4())
            name = (f"{at.strftime('%Y-%m-%dT%H-%M-%SZ')}-disk-{_slug(r.mount)}"
                    f"-above-{threshold}-{msg_id[:8]}.md")
            try:
                _write(root / INBOX_REL / name, message_of(r, threshold, at, msg_id))
                sent.append(f"{r.mount}>{threshold}%")
            except OSError:
                # Not sent: mark nothing new, so the next tick sends it.
                alerted = [t for t in alerted if t in prev]
        filesystems[r.mount] = {
            "alerted": alerted,
            "bytes_pct": r.bytes_pct,
            "inodes_pct": r.inodes_pct,
            "free_mb": r.free_mb,
            "free_inodes": r.free_inodes,
        }
    # A filesystem that was not read this time keeps what it had.
    for mount, entry in known.items():
        filesystems.setdefault(mount, entry)
    _write(state_path, json.dumps({
        "version": 1,
        "checked_at": at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "filesystems": filesystems,
    }, indent=2, sort_keys=True) + "\n")
    shares = " ".join(f"{r.mount}={r.share}%" for r in readings) or "no filesystem read"
    return f"{shares} sent={len(sent)}" + (f" ({', '.join(sent)})" if sent else "")
