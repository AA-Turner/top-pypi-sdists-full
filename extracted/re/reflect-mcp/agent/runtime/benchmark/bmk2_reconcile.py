# <!-- @scry.entry
# id: code.benchmark-lifecycle-reconciler~c39a1517
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:deliverable"
#   - "deliverable"
#   - "topic:lifecycle"
#   - "lifecycle"
#   - "topic:reconciler"
#   - "reconciler"
#   - "S-BMK2"
# summary: >
#   Benchmark lifecycle reconciler. Derives each deliverable's
#   lifecycle_status (declared / in-progress / accepted), started_at,
#   closed_at and verified_done from files the runtime already writes:
#   whether its linked inbox message is waiting or consumed, and whether
#   a followup naming that message is open, blocked or completed. Closes
#   the deliverable's tasks with it. Rules L1 to L9 of
#   design.benchmark-lifecycle-loop~4ff27575, plus L17: a linked notice
#   (report, btw, broadcast or readback from another track) does not hold
#   a finished deliverable open or reopen it. Runs at the planning pass,
#   wake start, wake end, and by hand (reflect benchmark reconcile).
#   Also: bmk2_reconcile, derive_lifecycle, reconcile_track,
#   reconcile_track_safely, deliverables stuck declared, lifecycle loop,
#   verified_done from acceptance list, closed_at stamp, backfilled,
#   no_followup, close_kind with-deliverable, L17 notice does not hold
#   open, unread notice overdue, HOLDING_KINDS, link_holds, L18 write
#   lock only for changed rows, read_s lock_wait_s lock_hold_s, database
#   is locked, L25 NamingLookup followup lookup built once per pass, slow
#   read pass.
# rationale: >
#   Before this module nothing in production moved a deliverable out of
#   declared (lesson.planner-deliverables-never-leave-declared~968c40d7).
#   Deriving state from facts needs no cooperation from working wakes.
# applies: >
#   debugging a deliverable stuck in declared or in-progress, changing
#   deliverable lifecycle rules, backfilling benchmark records, reading
#   why verified_done is false, wiring lifecycle into wake start or end
# seeded_questions:
#   - "How does a deliverable move from declared to in-progress?"
#   - "Who closes a deliverable?"
#   - "Why is verified_done false on an accepted deliverable?"
#   - "reflect benchmark reconcile backfill"
#   - "deliverable lifecycle reconciler L1 L9"
#   - "Why does an unread notice keep a deliverable overdue?"
#   - "which message kinds hold a deliverable open"
# @scry.entry.end -->
"""Benchmark lifecycle reconciler (design.benchmark-lifecycle-loop~4ff27575).

Two layers:

* ``derive_lifecycle(extras, facts)`` -- pure: maps a deliverable's extras
  and one track's file facts to the derived lifecycle fields.
* ``reconcile_track(...)`` -- gathers the facts for one track from its
  inbox and followup directories, reads the records from the ledgers
  (records.py) without the write lock, and takes it
  (``Records.write()``) only when a record would change: it then reads
  each such record again and writes its ledger line (L9, L18).

The reconciler never moves a message or a followup and never writes
anything except deliverable and task rows.
"""
# @scry.bind reconcile-impl~c39a1517 design.benchmark-lifecycle-loop~4ff27575#Rules
from __future__ import annotations

import re
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent.runtime.benchmark.bmk2_lifecycle import (
    STATUS_ACCEPTED,
    STATUS_DECLARED,
    STATUS_IN_PROGRESS,
    TASK_STATUS_DONE,
)
from agent.lib import acceptance as _acceptance
from agent.lib.inbox_protocol import got_followup_when_sent
from agent.runtime.benchmark.records import Records
from agent.runtime.holders import (
    first_frontmatter as _first_frontmatter,
    followup_names,
    holder_bases,
    normalize_ts,
    source_stem_from_head,
)

FOLLOWUP_OPEN = "open"
FOLLOWUP_BLOCKED = "blocked"
FOLLOWUP_COMPLETED = "completed"

# L13: v0.10.68 (the first reconciler) landed at this time. Before it
# every deliverable was `declared`, so a correction linked earlier was
# link-only and raised no counter.
RECONCILER_LIVE_AT = "2026-12-17T00:18:36Z"
UNDONE_NONE = "none"

_TRACK_IN_PATH_RE = re.compile(r"/tracks/([^/]+)/")
# L25: a message stem's leading timestamp. The lookahead lets finditer
# report every position in a followup's text where one starts.
_STEM_TIME_RE = re.compile(r"(?=(\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z))")

# L17: which linked messages can still create work for a deliverable.
#
# A linked message, and the followup that names it, holds a deliverable
# open (L2) and counts toward its close (L3, L5, L6) only when it can
# still create work for it:
#
# * the deliverable's own first message (the link with no relation and
#   is_correction false): the directive that opened the work;
# * a link the planner marked ``relation: correction`` (L15);
# * any message from the originator (or ``main``, the control session's
#   old address), whatever its kind. The originator's sends default to
#   kind ``report``, and most of their corrections and answers arrive as
#   ``report`` (design section 11: 168 of 176 replies);
# * a message from another track whose kind asks for something:
#   ``request``, ``directive``, ``decision``, ``deploy-request``,
#   ``amendment``, ``followup`` or ``recurring-task`` (the scheduler's
#   next run of a standing task);
# * a message whose kind or file the reconciler cannot read (as before L17).
#
# A ``report``, ``btw``, ``broadcast`` or ``readback`` from another track
# is a notice: it tells the holder something and asks for nothing. It does
# not hold the deliverable open while it waits unread, and its followup
# does not reopen it once the work is done. Originator bug d9b13e64,
# 2026-12-18: rtai-worker's "guide is live, nothing for you to do" report
# held the finished Gemini Live setup guide in-progress, then overdue.
#
# A notice that does ask for more work can still reopen the deliverable:
# when the holder that reads it writes an ``## Acceptance`` list into its
# followup, that followup holds the deliverable open like any other. The
# planner's reopen and rework counters (L7, L13) are not changed by L17.
#
# L3 still needs one completed followup. Where no followup for a holding
# message has completed (the first message was a btw, which gets no
# followup, or was read inside a running wake), any completed followup
# naming a linked message closes the deliverable, as before L17.
HOLDING_KINDS = frozenset({
    "request", "directive", "decision", "deploy-request", "amendment",
    "followup", "recurring-task",
})
ORIGINATOR_SENDERS = frozenset({"originator", "main"})
# L21 to L23 (section 21): the kinds a track's notice has, and the sender
# and kinds of a scheduled task's run. A schedule file's template sets the
# kind of what the scheduler sends; a ``request`` from it is a one-time
# trigger, not a run.
NOTICE_KINDS = frozenset({"report", "btw", "broadcast", "readback"})
RUN_SENDER = "scheduler"
RUN_KINDS = frozenset({"recurring-task", "audit-request"})


def notice(sender: str | None, kind: str | None) -> bool:
    """Whether a message is a notice: it asks for no change to the work.
    A report, btw, broadcast or readback from a named sender other than
    the originator. The planner (L21) and the relabel command (L23) both
    call this."""
    return bool(
        kind in NOTICE_KINDS and sender and sender not in ORIGINATOR_SENDERS
    )


def run(sender: str | None, kind: str | None) -> bool:
    """Whether a message is one run of a scheduled task. The planner (L22)
    and the relabel command (L23) both call this."""
    return sender == RUN_SENDER and kind in RUN_KINDS


# ------------------------------------------------------------------
# Facts
# ------------------------------------------------------------------


@dataclass(frozen=True)
class FollowupFact:
    """What the reconciler needs to know about one followup file."""

    name: str
    state: str                       # open | blocked | completed
    source_stem: str | None          # BOOT msg_id; None when self-filed
    text: str = ""                   # full text; used only when self-filed
    consumed_at: str | None = None   # BOOT frontmatter consumed_at
    closed_at: str | None = None     # stamp written by `reflect followup close`
    mtime: str | None = None         # file mtime, ISO UTC
    acceptance_items: int = 0        # checkbox items under ## Acceptance
    acceptance_unchecked: int = 0    # of which unchecked
    held_by_dispatch: bool = False   # plan unit held delivery wrote it
    released_at: str | None = None   # its last "## Released <time>"

    @property
    def unread_hold(self) -> bool:
        """Held by plan dispatch and not released: no wake has read the
        message it stands for, so the work has not started (plan design
        4.4)."""
        return self.held_by_dispatch and self.released_at is None

    @property
    def started_at(self) -> str | None:
        """When the work this followup stands for started: the release for
        a unit dispatch held, else the BOOT's consumed_at."""
        return self.released_at if self.held_by_dispatch else self.consumed_at

    def names(self, stem: str) -> bool:
        return followup_names(self.source_stem, self.text, stem, self.name)


class NamingLookup:
    """L25: finds the followups that name a message without asking them all.

    Built once from one list of followups, and answers from that list as it
    was then: build a new one when the facts are read again.  It only picks
    candidates; ``FollowupFact.names`` still decides (``followup_names``).
    """

    def __init__(self, followups: list[FollowupFact]) -> None:
        self._followups = list(followups)
        self._by_name: dict[str, list[int]] = {}
        self._by_source: dict[str, list[int]] = {}
        # Self-filed followups name any stem in their text: all of them, and
        # by each timestamp their text holds.
        self._self_filed: list[int] = []
        self._by_time: dict[str, set[int]] = {}
        for i, f in enumerate(self._followups):
            self._by_name.setdefault(f.name, []).append(i)
            if f.source_stem is not None:
                self._by_source.setdefault(f.source_stem, []).append(i)
                continue
            self._self_filed.append(i)
            for m in _STEM_TIME_RE.finditer(f.text):
                self._by_time.setdefault(m.group(1), set()).add(i)

    def naming(self, stems: list[str]) -> list[FollowupFact]:
        """The followups that name any of ``stems``, in the list's order."""
        found: set[int] = set()
        for stem in stems:
            head = _STEM_TIME_RE.match(stem)
            # A stem with no timestamp can be anywhere in any self-filed text.
            in_text = (self._by_time.get(head.group(1), ())
                       if head else self._self_filed)
            for hits in (self._by_name.get(f"{stem}.md", ()),
                         self._by_source.get(stem, ()), in_text):
                for i in hits:
                    if i not in found and self._followups[i].names(stem):
                        found.add(i)
        return [self._followups[i] for i in sorted(found)]


@dataclass
class TrackFacts:
    """One track's message and followup facts, keyed by message stem."""

    waiting: set[str] = field(default_factory=set)
    consumed: dict[str, str | None] = field(default_factory=dict)  # stem -> mtime
    followups: list[FollowupFact] = field(default_factory=list)
    # L17: stem -> message file, for reading its sender and kind on demand.
    paths: dict[str, Path] = field(default_factory=dict)
    # L17: stem -> (from, kind), filled from ``paths`` on first read; a
    # test may fill it directly. (None, None) when unreadable.
    headers: dict[str, tuple[str | None, str | None]] = field(default_factory=dict)

    def header_of(self, stem: str) -> tuple[str | None, str | None]:
        """(from, kind) of a message's frontmatter, read once and kept."""
        if stem in self.headers:
            return self.headers[stem]
        sender = kind = None
        p = self.paths.get(stem)
        if p is not None:
            try:
                with open(p, encoding="utf-8", errors="replace") as fh:
                    fm = _first_frontmatter(fh.read(4096))
            except OSError:
                fm = {}
            sender = (fm.get("from") or "").strip("'\"") or None
            kind = (fm.get("kind") or "").strip("'\"").lower() or None
        self.headers[stem] = (sender, kind)
        return sender, kind


@dataclass
class Derived:
    """Lifecycle fields the reconciler owns on a deliverable."""

    lifecycle_status: str
    started_at: str | None = None
    started_at_source: str | None = None
    closed_at: str | None = None
    closed_at_source: str | None = None
    verified_done: bool = False
    message_consumed_at: dict[str, str] = field(default_factory=dict)
    no_followup: bool = False
    foreign_stems: set[str] = field(default_factory=set)
    notice_stems: set[str] = field(default_factory=set)  # L17


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


def _iso_from_epoch(t: float) -> str:
    return datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def message_stem(msg_path: str) -> str:
    """File stem of a linked message path (the name it keeps when consumed)."""
    return Path(str(msg_path)).stem


def is_foreign_link(m: dict[str, Any], track: str | None, facts: TrackFacts) -> bool:
    """L11: a linked message is foreign to track T when it is neither
    waiting nor consumed under T and its msg_path lies under another
    track's directory. Once flagged ``foreign: true`` it stays foreign.
    """
    if m.get("foreign"):
        return True
    if not track or not m.get("msg_path"):
        return False
    stem = message_stem(m["msg_path"])
    if stem in facts.waiting or stem in facts.consumed:
        return False
    hit = _TRACK_IN_PATH_RE.search(str(m["msg_path"]))
    return bool(hit) and hit.group(1) != track


def link_holds(m: dict[str, Any], facts: TrackFacts) -> bool:
    """L17: whether a linked message can still create work for its
    deliverable (see HOLDING_KINDS above for the rule and why)."""
    relation = m.get("relation")
    if relation == "correction":
        return True
    if relation == "unrelated":
        return False
    if relation is None and not m.get("is_correction"):
        return True  # the deliverable's own first message
    sender, kind = facts.header_of(message_stem(m["msg_path"]))
    if kind is None:
        return True
    if sender in ORIGINATOR_SENDERS:
        return True
    return kind in HOLDING_KINDS


def parse_acceptance(text: str) -> tuple[int, int]:
    """(items, unchecked) over every ``## Acceptance`` section in text.

    Delegates to the shared parser in ``agent/lib/acceptance.py``, the
    same one the followup close gate uses
    (code.acceptance-checkbox-parser~c2e181a5). Do not parse here.
    """
    items = _acceptance.acceptance_items(text)
    return len(items), sum(1 for i in items if not i.checked)


# ------------------------------------------------------------------
# Pure derivation (L1 to L6)
# ------------------------------------------------------------------


def derive_lifecycle(
    extras: dict[str, Any], facts: TrackFacts, *,
    lookup: NamingLookup | None = None,
) -> Derived:
    """Map a deliverable's extras and its track's facts to lifecycle fields.

    Linked messages foreign to the owning track (L11) are left out of
    L1 to L6 entirely and reported in ``foreign_stems``.

    ``lookup`` is a ``NamingLookup`` of ``facts.followups`` (L25). A caller
    that derives many deliverables from one read of the files builds it once
    and passes it; without it one is built for this call.
    """
    track = extras.get("owning_track")
    stems: list[str] = []
    foreign: set[str] = set()
    for m in extras.get("inbox_messages") or []:
        if not (isinstance(m, dict) and m.get("msg_path")):
            continue
        if is_foreign_link(m, track, facts):
            foreign.add(message_stem(m["msg_path"]))
        else:
            stems.append(message_stem(m["msg_path"]))
    if lookup is None:
        lookup = NamingLookup(facts.followups)
    naming = lookup.naming(stems)
    notices = {
        message_stem(m["msg_path"])
        for m in extras.get("inbox_messages") or []
        if isinstance(m, dict) and m.get("msg_path")
        and message_stem(m["msg_path"]) in stems
        and not link_holds(m, facts)
    }
    holding = [s for s in stems if s not in notices]
    # L17: a followup that names only notices counts only when its holder
    # wrote an acceptance list into it (the notice asked for work).
    work = [
        f for f in naming
        if any(f.names(s) for s in holding) or f.acceptance_items > 0
    ]

    # L1 started: any message consumed. The copy that held delivery keeps in
    # .consumed/ is not consumed until its followup is released.
    consumed_stems = [
        s for s in stems if s in facts.consumed
        and not any(f.source_stem == s and f.unread_hold for f in naming)
    ]
    started = bool(consumed_stems)
    msg_consumed_at: dict[str, str] = {}
    for s in consumed_stems:
        boot = sorted(
            t for t in (normalize_ts(f.started_at) for f in naming
                        if f.source_stem == s) if t
        )
        if boot:
            msg_consumed_at[s] = boot[0]
        elif facts.consumed.get(s):
            msg_consumed_at[s] = facts.consumed[s]
    started_at = started_at_source = None
    boot_all = sorted(
        t for t in (normalize_ts(f.started_at) for f in naming
                    if f.source_stem in consumed_stems) if t
    )
    if boot_all:
        started_at, started_at_source = boot_all[0], "followup"
    elif msg_consumed_at:
        started_at, started_at_source = min(msg_consumed_at.values()), "mtime"

    # L2 open: a holding message waiting, or a work followup open or
    # blocked. Notices (L17) neither hold nor reopen.
    is_open = any(s in facts.waiting for s in holding) or any(
        f.state in (FOLLOWUP_OPEN, FOLLOWUP_BLOCKED) for f in work
    )
    completed = [f for f in work if f.state == FOLLOWUP_COMPLETED] or [
        f for f in naming if f.state == FOLLOWUP_COMPLETED
    ]

    # L20: a holding message that is in no inbox of the track can never be
    # consumed (it was moved into followup/, or written to a folder no wake
    # here reads). A completed followup that names it shows the work ended.
    ended_unread = any(
        f.names(s) for s in holding
        if s not in facts.waiting and s not in facts.consumed
        for f in completed
    )

    # L3 closed.
    closed = (started or ended_unread) and not is_open and bool(completed)
    # L14: a consumed message that should have a followup and has none.
    # With no followup and no such message, nothing will ever close the
    # record: it closes here, when nothing holds it open.
    no_followup = started and not naming and any(
        got_followup_when_sent(facts.header_of(s)[1]) for s in consumed_stems
    )
    noted = (started and not is_open and not naming and not no_followup
             and bool(msg_consumed_at))
    closed = closed or noted

    d = Derived(
        lifecycle_status=(
            STATUS_ACCEPTED if closed
            else STATUS_IN_PROGRESS if started
            else STATUS_DECLARED
        ),
        started_at=started_at,
        started_at_source=started_at_source,
        message_consumed_at=msg_consumed_at,
        no_followup=no_followup,
        foreign_stems=foreign,
        notice_stems=notices,
    )
    if noted:
        # L14: the close time is the last read; nothing was checked.
        d.closed_at = max(msg_consumed_at.values())
        d.closed_at_source = "consumed"
    elif closed:
        # L5 close time: latest stamp, else latest mtime.
        times = []
        for f in completed:
            stamp = normalize_ts(f.closed_at)
            if stamp:
                times.append((stamp, "stamp"))
            elif f.mtime:
                times.append((f.mtime, "mtime"))
        if times:
            d.closed_at, d.closed_at_source = max(times)
        # L6 verified: every completed followup fully checked, >=1 item.
        d.verified_done = all(
            f.acceptance_items > 0 and f.acceptance_unchecked == 0
            for f in completed
        )
    return d


def counter_raised_by(m: dict[str, Any], d: Derived) -> str:
    """L13: which counter a correction attach raised, read back from times.

    1. none if linked before the reconciler went live (all declared then);
    2. none if the deliverable has no started_at or was linked before it;
    3. rework_count if the derived closed_at is at or before linked_at;
    4. otherwise reopen_count.
    Non-corrections raised nothing.
    """
    if not m.get("is_correction"):
        return UNDONE_NONE
    linked = normalize_ts(m.get("linked_at"))
    if not linked or linked < RECONCILER_LIVE_AT:
        return UNDONE_NONE
    started = normalize_ts(d.started_at)
    if not started or linked < started:
        return UNDONE_NONE
    closed = normalize_ts(d.closed_at)
    if closed and closed <= linked:
        return "rework_count"
    return "reopen_count"


def apply_derived(extras: dict[str, Any], d: Derived) -> dict[str, Any]:
    """Copy of extras with the reconciler's own fields set from d."""
    out = dict(extras)
    out["lifecycle_status"] = d.lifecycle_status
    for key, val in (
        ("started_at", d.started_at),
        ("started_at_source", d.started_at_source),
        ("closed_at", d.closed_at),
        ("closed_at_source", d.closed_at_source),
    ):
        if val is not None or key in out:
            out[key] = val
    out["verified_done"] = bool(d.verified_done)
    msgs = []
    for m in out.get("inbox_messages") or []:
        if isinstance(m, dict) and m.get("msg_path"):
            stem = message_stem(m["msg_path"])
            if stem in d.foreign_stems:
                if not m.get("foreign"):
                    m = {**m, "foreign": True}
                if "undone" not in m:
                    # L13: take back the counter this link raised, once.
                    counter = counter_raised_by(m, d)
                    if counter != UNDONE_NONE:
                        out[counter] = max(0, int(out.get(counter) or 0) - 1)
                    m = {**m, "undone": counter}
            elif not m.get("consumed_at"):
                ts = d.message_consumed_at.get(stem)
                if ts:
                    m = {**m, "consumed_at": ts}
        msgs.append(m)
    if "inbox_messages" in out:
        out["inbox_messages"] = msgs
    return out


# ------------------------------------------------------------------
# Fact gathering (filesystem)
# ------------------------------------------------------------------


def _inbox_dirs(track_dir: Path) -> list[Path]:
    """Every holder inbox of a track: inbox/, inbox/.routing-n0/, .instances/<n>/inbox/."""
    dirs: list[Path] = []
    for n, base in holder_bases(track_dir):
        dirs.append(base / "inbox")
        if n == 0:
            dirs.append(base / "inbox" / ".routing-n0")
            dirs.append(base / "inbox" / "from-originator")
    return dirs


def _md_files(d: Path) -> list[Path]:
    try:
        return [p for p in d.iterdir() if p.suffix == ".md" and p.is_file()]
    except OSError:
        return []


def _mtime_iso(p: Path) -> str | None:
    try:
        return _iso_from_epoch(p.stat().st_mtime)
    except OSError:
        return None


_RELEASED_RE = re.compile(r"^## Released (\S+)\s*$", re.M)


def _followup_fact(p: Path, state: str) -> FollowupFact | None:
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    src = source_stem_from_head(p.stem, text)
    fm = _first_frontmatter(text)
    # Parsed in every state: L6 reads completed lists, L17 reads whether a
    # followup that names only a notice has a list at all.
    items, unchecked = parse_acceptance(text)
    return FollowupFact(
        name=p.name,
        state=state,
        source_stem=src,
        text=text if src is None else "",
        consumed_at=fm.get("consumed_at"),
        closed_at=fm.get("closed_at"),
        mtime=_mtime_iso(p),
        acceptance_items=items,
        acceptance_unchecked=unchecked,
        held_by_dispatch=fm.get("held_delivery") == "dispatch",
        released_at=(_RELEASED_RE.findall(text) or [None])[-1],
    )


def gather_track_facts(track_dir: Path) -> TrackFacts:
    """Read one track's inboxes and followups into TrackFacts."""
    facts = TrackFacts()
    for d in _inbox_dirs(track_dir):
        for p in _md_files(d):
            facts.waiting.add(p.stem)
            facts.paths[p.stem] = p
        for p in _md_files(d / ".consumed"):
            facts.consumed[p.stem] = _mtime_iso(p)
            facts.paths.setdefault(p.stem, p)
    for _n, base in holder_bases(track_dir):
        fdir = base / "followup"
        for sub, state in (
            (fdir, FOLLOWUP_OPEN),
            (fdir / "blocked-on-trigger", FOLLOWUP_BLOCKED),
            (fdir / ".completed", FOLLOWUP_COMPLETED),
        ):
            for p in _md_files(sub):
                f = _followup_fact(p, state)
                if f is not None:
                    facts.followups.append(f)
    return facts


# ------------------------------------------------------------------
# Writing (L8, L9)
# ------------------------------------------------------------------


@dataclass
class ReconcileResult:
    track: str
    deliverables: int = 0
    changed: int = 0
    tasks_closed: int = 0
    no_followup: int = 0
    by_status: dict[str, int] = field(default_factory=dict)
    verified_done: int = 0
    foreign_links: int = 0
    undone: int = 0  # L13 counters taken back this run
    foreign_ids: list[str] = field(default_factory=list)
    missing_links: int = 0  # linked under T but neither waiting nor consumed
    elapsed_s: float = 0.0
    # L18: the read pass (files, rows, derivation), then the wait for and
    # the hold of the records write lock.  Both stay 0 when no lock was taken.
    read_s: float = 0.0
    lock_wait_s: float = 0.0
    lock_hold_s: float = 0.0
    locked: bool = False


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def close_tasks_with(extras: dict[str, Any], closed_at: str | None) -> dict[str, Any] | None:
    """L8: closed copy of a task's extras, or None if already closed."""
    if extras.get("task_lifecycle_status") == TASK_STATUS_DONE:
        return None
    out = dict(extras)
    out["task_lifecycle_status"] = TASK_STATUS_DONE
    out["closed_at"] = closed_at
    out["close_kind"] = "with-deliverable"
    return out


def ledger_event(old: dict[str, Any], new: dict[str, Any]) -> str:
    """The ledger event name for a deliverable change the reconciler makes:
    "start" when it becomes in-progress, "close" when it becomes accepted,
    "reconcile" for any other derived change (a foreign mark, a counter
    taken back, a consumed_at stamp)."""
    before, after = old.get("lifecycle_status"), new.get("lifecycle_status")
    if after != before and after == STATUS_ACCEPTED:
        return "close"
    if after != before and after == STATUS_IN_PROGRESS:
        return "start"
    return "reconcile"


def _linked_stems(extras: dict[str, Any]) -> set[str]:
    """Stems of the messages linked to a deliverable.  Only planner-linked
    records (inbox_messages[i].msg_path) are derived; seed records without
    a message link are left alone."""
    return {
        message_stem(m["msg_path"])
        for m in extras.get("inbox_messages") or []
        if isinstance(m, dict) and m.get("msg_path")
    }


def _read_rows(
    records: Records, track_name: str
) -> tuple[list[tuple[str, dict[str, Any]]], list[tuple[str, dict[str, Any], Any]]]:
    """L18: the track's deliverables and every task, from the records.
    One task read for the whole track, never one per deliverable.  Takes
    no write lock."""
    deliverables = [
        (r["id"], r["extras"]) for r in records.deliverables(
            where=lambda ex: ex.get("owning_track") == track_name)
    ]
    tasks = [
        (r["id"], r["extras"], r["extras"].get("deliverable_id"))
        for r in records.tasks(where=lambda ex: ex.get("deliverable_id"))
    ]
    return deliverables, tasks


def _row_extras(records: Records, doc_id: str) -> dict[str, Any] | None:
    row = records.get(doc_id)
    return row["extras"] if row else None


def _take_write_lock(records: Records):
    return records.write()


def reconcile_track(
    track_name: str,
    *,
    tracks_root: Path,
    db_path: Path,
    backfill: bool = False,
    facts: TrackFacts | None = None,
) -> ReconcileResult:
    """Derive and write lifecycle state for every deliverable owned by a track.

    L18: reads files and rows without the write lock and works out which
    rows would change.  When none would, returns without taking the lock.
    Otherwise it takes the records write lock, reads each of those rows again by
    id, derives from the row as it is then and writes it (L9), so a
    concurrent planner attach cannot be overwritten.  A row another writer
    changes after the read pass is seen at the next run.
    Idempotent: a second run on the same files changes nothing.
    """
    t0 = time.monotonic()
    res = ReconcileResult(track=track_name)
    if not db_path.exists():
        return res
    given_facts = facts is not None
    if facts is None:
        facts = gather_track_facts(tracks_root / track_name)
    lookup = NamingLookup(facts.followups)
    records = Records.at(tracks_root)
    rows, task_rows = _read_rows(records, track_name)
    seen_stems: dict[str, set[str]] = {}
    to_change: list[str] = []
    accepted: set[str] = set()
    for doc_id, extras in rows:
        stems = _linked_stems(extras)
        if not stems:
            continue
        seen_stems[doc_id] = stems
        res.deliverables += 1
        d = derive_lifecycle(extras, facts, lookup=lookup)
        new = apply_derived(extras, d)
        if new != extras:
            to_change.append(doc_id)
        res.by_status[d.lifecycle_status] = res.by_status.get(d.lifecycle_status, 0) + 1
        if d.no_followup:
            res.no_followup += 1
        if d.foreign_stems:
            res.foreign_links += len(d.foreign_stems)
            res.foreign_ids.append(doc_id)
        # apply_derived keeps the list's order and length.
        res.undone += sum(
            1 for old, m in zip(extras.get("inbox_messages") or [],
                                new.get("inbox_messages") or [])
            if isinstance(m, dict) and isinstance(old, dict)
            and "undone" not in old
            and m.get("undone") not in (None, UNDONE_NONE)
        )
        res.missing_links += sum(
            1 for m in extras.get("inbox_messages") or []
            if isinstance(m, dict) and m.get("msg_path")
            and message_stem(m["msg_path"]) not in d.foreign_stems
            and message_stem(m["msg_path"]) not in facts.waiting
            and message_stem(m["msg_path"]) not in facts.consumed
        )
        if d.lifecycle_status == STATUS_ACCEPTED:
            accepted.add(doc_id)
            if d.verified_done:
                res.verified_done += 1
    # L8: the open tasks of deliverables that derive as accepted.
    open_tasks: list[tuple[str, str]] = [
        (task_id, owner)
        for task_id, task_extras, owner in task_rows
        if owner in accepted
        and close_tasks_with(task_extras, None) is not None
    ]
    res.read_s = time.monotonic() - t0
    targets = list(dict.fromkeys(to_change + [o for _t, o in open_tasks]))
    if not targets:
        res.elapsed_s = time.monotonic() - t0
        return res
    t_ask = time.monotonic()
    with _take_write_lock(records) as w:
        t_held = time.monotonic()
        res.locked = True
        res.lock_wait_s = t_held - t_ask
        current: dict[str, dict[str, Any]] = {}
        for doc_id in targets:
            extras = _row_extras(records, doc_id)
            if (extras is not None
                    and extras.get("owning_track") == track_name
                    and _linked_stems(extras)):
                current[doc_id] = extras
        # A message linked since the read pass is not in the facts
        # read then, and without them it would not hold its
        # deliverable open: read the files again.
        if not given_facts and any(
            _linked_stems(e) - seen_stems[i] for i, e in current.items()
        ):
            facts = gather_track_facts(tracks_root / track_name)
            lookup = NamingLookup(facts.followups)
        closed_at: dict[str, str | None] = {}
        for doc_id, extras in current.items():
            d = derive_lifecycle(extras, facts, lookup=lookup)
            new = apply_derived(extras, d)
            if new != extras:
                if backfill:
                    new["backfilled"] = True
                # One ledger line per changed record.
                w.update(doc_id, new, ledger_event(extras, new), "reconciler")
                res.changed += 1
            if d.lifecycle_status == STATUS_ACCEPTED:
                closed_at[doc_id] = d.closed_at
        for task_id, owner in open_tasks:
            if owner not in closed_at:
                continue
            task_extras = _row_extras(records, task_id)
            if task_extras is None or task_extras.get("deliverable_id") != owner:
                continue
            closed = close_tasks_with(task_extras, closed_at[owner])
            if closed is None:
                continue
            if backfill:
                closed["backfilled"] = True
            w.update(task_id, closed, "close", "reconciler")
            res.tasks_closed += 1
        res.lock_hold_s = time.monotonic() - t_held
    res.elapsed_s = time.monotonic() - t0
    return res


def reconcile_track_safely(
    track_name: str,
    project_root: Path,
    *,
    where: str = "",
    tracks_root: Path | None = None,
    db_path: Path | None = None,
) -> ReconcileResult | None:
    """reconcile_track for a run point: never raises; logs one line on failure."""
    try:
        if db_path is None:
            from agent.lib.scry_path import resolve_project_db

            db_path = resolve_project_db(Path(project_root))
        return reconcile_track(
            track_name,
            tracks_root=tracks_root or Path(project_root) / "agent" / "runtime" / "tracks",
            db_path=db_path,
        )
    except Exception as exc:  # noqa: BLE001
        try:
            print(
                f"[bmk2-reconcile]{'[' + where + ']' if where else ''} "
                f"{track_name}: {type(exc).__name__}: {exc}",
                file=sys.stderr,
            )
        except Exception:  # noqa: BLE001
            pass
        return None


# ------------------------------------------------------------------
# By hand: reflect benchmark reconcile [--track T | --all] [--backfill]
# ------------------------------------------------------------------


def owning_tracks(tracks_root: Path) -> list[str]:
    """Every owning_track named on a deliverable."""
    return sorted({
        str(r["extras"]["owning_track"])
        for r in Records.at(tracks_root).deliverables(
            where=lambda ex: ex.get("owning_track"))
    })


def reconcile_many(
    project_root: Path,
    *,
    track: str | None = None,
    backfill: bool = False,
) -> list[ReconcileResult]:
    """Run the reconciler over one track, or every owning track when None.

    Unlike the run-point wrapper this raises, so a hand run shows errors.
    """
    from agent.lib.scry_path import resolve_project_db

    project_root = Path(project_root)
    db_path = resolve_project_db(project_root)
    tracks_root = project_root / "agent" / "runtime" / "tracks"
    names = [track] if track else owning_tracks(tracks_root)
    out: list[ReconcileResult] = []
    for name in names:
        if not (tracks_root / name).is_dir():
            continue
        out.append(
            reconcile_track(
                name, tracks_root=tracks_root, db_path=db_path, backfill=backfill
            )
        )
    return out
