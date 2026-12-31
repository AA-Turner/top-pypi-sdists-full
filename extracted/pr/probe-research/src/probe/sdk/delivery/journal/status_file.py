"""StatusFile: status.json -- write the queue's banner counts, read them back with auth blocks and refusals."""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
import uuid

from probe.foundation.durable.durable import SYNC_FULL, file_lock, now_iso, write_text_atomic
from probe.sdk.delivery.journal.failures.failed_runs import fold_failed_runs
from probe.sdk.delivery.status_fields import QueueStatus, StatusField, WrittenStatus, get_oldest_awaited


#: Counts a root's `read_status` adds up from its delivery namespace, and from its credential queues.
_SUMMED_FROM_DELIVERY = (
    StatusField.PENDING,
    StatusField.PENDING_BYTES,
    StatusField.FAILED,
    StatusField.HELD,
    StatusField.DISCARDED,
)
_SUMMED_FROM_CREDENTIAL_QUEUES = (
    StatusField.PENDING,
    StatusField.PENDING_BYTES,
    StatusField.FAILED,
    StatusField.WAITING,
    StatusField.HELD,
    StatusField.DISCARDED,
    StatusField.REPLACED,
    StatusField.REPEATED_CLOSES,
)
#: Writes a drain set aside for good show in the banner until a day after the last one (B-7).
DISCARDS_SHOWN_FOR = timedelta(days=1)


def count_recent_discards(status: Any) -> int:
    """status.json's `discarded` (writes the drains set aside, refused for good), 0 once a day passed since the
    last one: `discarded/` is never pruned, so the banner shows news, not the folder."""
    if not isinstance(status, dict):
        return 0
    try:
        last = datetime.fromisoformat(str(status.get(StatusField.DISCARDED_AT)))
    except ValueError:
        return 0
    if last.tzinfo is None or datetime.now(timezone.utc) - last > DISCARDS_SHOWN_FOR:
        return 0
    return _status_count(status.get(StatusField.DISCARDED))


def auth_blocked_since(status: QueueStatus | None, fingerprints=None) -> str | None:
    """When delivery was last refused a credential (401/403), from a status.json dict, or None.
    Either the queue-wide block (`auth_blocked_since`: writes of a release stamping no
    credential) or, since #2041, a credential the drain set aside (`refused_fingerprints`,
    fingerprint -> when), which is how every write a current release queues is refused, so the
    queue-wide field alone no longer shows a revoked token. ``fingerprints`` limits the second
    to those credentials (a client's own). Both stamps are rewritten at each refusal (the
    credential cooldown counts from the latest): this is the LATEST refusal, not the first."""
    if not isinstance(status, dict):
        return None
    blocked = status.get(StatusField.AUTH_BLOCKED_SINCE) or None
    refused = status.get(StatusField.REFUSED_FINGERPRINTS)
    if not blocked and isinstance(refused, dict) and refused:
        # An adopted credential's writes go out with the login now: its old token's refusal
        # blocks nothing (`probe outbox adopt`, the rescue).
        adopted = _read_records(_adoptions_path())
        stamps = sorted(
            str(at)
            for fp, at in refused.items()
            if at and (fingerprints is None or fp in fingerprints) and fp not in adopted
        )
        blocked = stamps[0] if stamps else None
    return blocked


def _status_count(value: Any) -> int:
    """A status.json count, 0 for one that is not a number."""
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError, OverflowError):
        return 0


def _forget_idle_refusals(status: dict, queue: Path) -> None:
    """A refusal stops writes; once a queue holds none it stops nothing. Its record outlives
    them when they go any other way than delivery (a discard, an older release's cleanup) and
    then said "auth-blocked" on every command and reported a stuck queue every six hours for an
    empty queue. So a queue with no write pending (count 0 and neither `ops/` nor
    `multipart/ops/` holds one) reads with no refusal and nothing held. The file keeps what the
    drain wrote: a credential that queues again is refused at most once more."""
    if _status_count(status.get(StatusField.PENDING)) > 0:
        return
    if not (
        status.get(StatusField.REFUSED_FINGERPRINTS)
        or status.get(StatusField.AUTH_BLOCKED_SINCE)
        or status.get(StatusField.HELD)
    ):
        return
    # The count is the last write's; the folders are the truth (a failed status write leaves a
    # stale 0 beside writes still queued).
    for folder in (queue / "ops", queue / "multipart" / "ops"):
        try:
            if any(n.endswith(".json") for n in os.listdir(folder)):
                return
        except FileNotFoundError:
            continue
        except OSError:
            return
    status[StatusField.REFUSED_FINGERPRINTS] = {}
    status.pop(StatusField.SCOPE_REFUSED_FINGERPRINTS, None)
    status.pop(StatusField.REFUSED_KEY_VARIABLES, None)
    status[StatusField.AUTH_BLOCKED_SINCE] = None
    status[StatusField.HELD] = 0
    status[StatusField.CLOSE_HELD] = 0
    status.pop(StatusField.SCOPE_HELD, None)


def _is_scope_only_last_error(last_error: Any) -> bool:
    """Whether ``last_error`` names a scope/project 403 rather than a refused credential."""
    from probe.sdk.settings.key_refusal import credential_refused

    kind, _, message = str(last_error or "").partition(": ")
    return kind == "ScopeError" and not credential_refused(403, message)


def _blocked_marker(status: QueueStatus) -> QueueStatus:
    """One queue's own status.json as `blocked_oldest_pending` (its oldest write) and
    `blocked_reason`, when what it holds waits on a credential: `auth_blocked` (an older
    client's queue-wide block), `credential_refused` (writes held with a credential the API
    refused) or `held` (writes held for a credential nothing here has). A close held for its
    run's writes in another queue (`close_held`) or a scope/project 403 (`scope_held`) is not.
    Judged per queue, so `read_status`'s fold never pairs one queue's old backlog with
    another's fresh hold."""
    pending = _status_count(status.get(StatusField.PENDING))
    oldest = status.get(StatusField.OLDEST_PENDING)
    held = (
        _status_count(status.get(StatusField.HELD))
        - _status_count(status.get(StatusField.CLOSE_HELD))
        - _status_count(status.get(StatusField.SCOPE_HELD))
    )
    refused = status.get(StatusField.REFUSED_FINGERPRINTS)
    scope_refused = status.get(StatusField.SCOPE_REFUSED_FINGERPRINTS)
    scope_fps = set(scope_refused) if isinstance(scope_refused, dict) else set()
    non_scope_refused = (
        {fp: at for fp, at in refused.items() if fp not in scope_fps} if isinstance(refused, dict) else {}
    )
    if pending <= 0 or not oldest:
        reason = None
    elif status.get(StatusField.AUTH_BLOCKED_SINCE) and not _is_scope_only_last_error(status.get(StatusField.LAST_ERROR)):
        reason = "auth_blocked"
    elif held > 0:
        reason = "credential_refused" if non_scope_refused else "held"
    else:
        reason = None
    return QueueStatus(blocked_oldest_pending=oldest if reason else None, blocked_reason=reason)


def _older_block(status: QueueStatus, child: QueueStatus) -> QueueStatus:
    """Of two folded queues' blocks (`_blocked_marker`), the one blocked longest."""
    mine = status.get(StatusField.BLOCKED_OLDEST_PENDING)
    theirs = child.get(StatusField.BLOCKED_OLDEST_PENDING)
    if theirs and (not mine or str(theirs) < str(mine)):
        return QueueStatus(blocked_oldest_pending=theirs, blocked_reason=child.get(StatusField.BLOCKED_REASON))
    reason = status.get(StatusField.BLOCKED_REASON) if mine else None
    return QueueStatus(blocked_oldest_pending=mine or None, blocked_reason=reason)


def _get_older(mine: str | None, theirs: str | None) -> str | None:
    """The older of two queues' stamps, either of which may be missing."""
    return min(filter(None, (mine, theirs)), default=None)


def _add_logged_rows(status: QueueStatus | None, rows: list, unreadable: list) -> QueueStatus | None:
    """``status`` with the rows logged but not in line yet (`read_unlanded_rows`), and their age: as old as any write
    in line."""
    if not rows and not unreadable:
        return status
    status = QueueStatus(**(status or {}))
    if unreadable:
        status[StatusField.UNREADABLE_ROW_FILES] = len(unreadable)
    if rows:
        status[StatusField.LOGGED_ROWS] = sum(one.count for one in rows)
        since = datetime.fromtimestamp(min(one.since for one in rows), timezone.utc).isoformat()
        awaited = _get_older(get_oldest_awaited(status), since)
        status[StatusField.OLDEST_PENDING] = _get_older(status.get(StatusField.OLDEST_PENDING), since)
        status[StatusField.OLDEST_AWAITED] = awaited
    return status


def _fold_failed_runs(status: QueueStatus, child: QueueStatus) -> None:
    """The runs of both queues' failed writes on `status`, before its counts take the child's."""
    failed_runs = fold_failed_runs((status, child))
    status.pop(StatusField.FAILED_RUNS, None)
    if failed_runs is not None:
        status[StatusField.FAILED_RUNS] = failed_runs


class StatusFileMixin:
    """Part of Journal: its methods run with `self` the Journal; fold_parts() copies them into Journal."""

    # -- status -------------------------------------------------------------
    @staticmethod
    def _count_dir(directory: Path) -> tuple[int, str | None]:
        """(count, first filename) without parsing op bodies. Runs on EVERY append, so it must
        stay O(directory listing), not O(total bytes queued) (perf review: a training loop
        enqueuing offline was O(N^2))."""
        if not directory.exists():
            return 0, None
        names = sorted(n for n in os.listdir(directory) if n.endswith(".json"))
        return len(names), names[0] if names else None

    def _write_status_locked(
        self,
        *,
        unstaged_low_disk: int = 0,
        recount: bool = True,
        pending_delta: int = 0,
        pending_bytes_delta: int = 0,
        enqueued_at: str | None = None,
        is_awaited: bool = True,
        set_pending: int | None = None,
        known: dict | None = None,
        sync: str = SYNC_FULL,
        new_dead_letters: list | None = None,
        torn_delta: int = 0,
        discarded_delta: int = 0,
        replaced_delta: int = 0,
        repeated_closes_delta: int = 0,
        recounted: tuple[int, int, int, str | None, str | None] | None = None,
        **extra: Any,
    ) -> int:
        """Rewrite status.json; returns the pending count written. An append carries its own delta
        (``recount=False``, ``set_pending``); a drain recounts, parsing only ops ``known`` misses (plan
        1.9). ``recounted``: a recount the caller made outside the lock and proved current (`generation`, T20).
        Banner-grade: briefly off after a hard kill is accepted."""
        previous: dict = {}
        try:
            previous = json.loads(self.status_file.read_text())
        except (OSError, json.JSONDecodeError):
            pass
        if recount:
            pending_count, failed_count, pending_bytes, oldest, awaited = (
                recounted if recounted is not None else self._count_queue(known)
            )
        else:
            pending_count = (
                max(0, set_pending)
                if set_pending is not None
                else max(0, int(previous.get(StatusField.PENDING) or 0) + pending_delta)
            )
            failed_count = int(previous.get(StatusField.FAILED) or 0)
            pending_bytes = max(0, int(previous.get(StatusField.PENDING_BYTES) or 0) + pending_bytes_delta)
            oldest, awaited = previous.get(StatusField.OLDEST_PENDING), get_oldest_awaited(previous)
            if pending_count == 0:
                oldest = awaited = None
            elif pending_delta > 0:
                # First op onto an empty queue: this append IS the oldest.
                oldest = oldest or enqueued_at
                awaited = awaited or (enqueued_at if is_awaited else None)
        status = WrittenStatus(
            schema=SCHEMA,
            updated_at=now_iso(),
            pending=pending_count,
            pending_bytes=pending_bytes,
            failed=failed_count,
            oldest_pending=oldest,
            paused=self.is_paused(should_follow=False),  # under the append lock: never the network home
            auth_blocked_since=previous.get(StatusField.AUTH_BLOCKED_SINCE),
            # Per-credential refusals (#2041 review): fingerprint -> when the API last refused it.
            # Carried like the block above.
            refused_fingerprints=previous.get(StatusField.REFUSED_FINGERPRINTS) or {},
            # Ops the last drain pass had to leave held (another credential, a refused one, a close
            # waiting on another queue) and when: a kick adding nothing deliverable need not fork a
            # worker (#2041 round 3). Carried like the fields around it.
            held=int(previous.get(StatusField.HELD) or 0),
            # Of those, closes waiting on their run's writes in another queue
            # (at most CLOSE_HOLD_MAX_SECONDS): held, but not stuck.
            close_held=int(previous.get(StatusField.CLOSE_HELD) or 0),
            held_at=previous.get(StatusField.HELD_AT),
            last_error=previous.get(StatusField.LAST_ERROR),
            # Monotonic tally of uploads that DEGRADED to unstaged for want of disk headroom,
            # carried forward like the fields above. Counting by scanning ops would make every
            # append O(queue), the regression the O(1) status rewrite fixed.
            unstaged_low_disk=(
                int(previous.get(StatusField.UNSTAGED_LOW_DISK) or 0) + int(unstaged_low_disk)
            ),
            # Tally of torn op files moved to failed/ (plan T6), carried like the one above.
            torn=int(previous.get(StatusField.TORN) or 0) + int(torn_delta),
            # Older versions of a big file skipped for a newer one, carried like `torn` (D1).
            replaced=int(previous.get(StatusField.REPLACED) or 0) + int(replaced_delta),
            # Past attempts' closes skipped as repeats of their run's end (T3), carried like `replaced`.
            repeated_closes=int(previous.get(StatusField.REPEATED_CLOSES) or 0) + int(repeated_closes_delta),
            # Writes a drain set aside to discarded/ in the last day, for the banner (B-7).
            discarded=count_recent_discards(previous) + max(0, int(discarded_delta)),
            discarded_at=now_iso() if discarded_delta > 0 else previous.get(StatusField.DISCARDED_AT),
            generation=uuid.uuid4().hex[:16],
        )
        if failed_count:
            before = previous.get(StatusField.FAILED_RUNS)
            failed_runs = self.failed_run_finder.find(before) if recount else before
            if failed_runs is not None:
                status[StatusField.FAILED_RUNS] = failed_runs
        if awaited != oldest:
            status[StatusField.OLDEST_AWAITED] = awaited
        if previous.get(StatusField.SCOPE_REFUSED_FINGERPRINTS):
            status[StatusField.SCOPE_REFUSED_FINGERPRINTS] = previous[StatusField.SCOPE_REFUSED_FINGERPRINTS]
        if previous.get(StatusField.REFUSED_KEY_VARIABLES):
            status[StatusField.REFUSED_KEY_VARIABLES] = previous[StatusField.REFUSED_KEY_VARIABLES]
        if _status_count(previous.get(StatusField.SCOPE_HELD)) > 0:
            status[StatusField.SCOPE_HELD] = _status_count(previous.get(StatusField.SCOPE_HELD))
        status.update(extra)
        if not status.get(StatusField.SCOPE_REFUSED_FINGERPRINTS):
            status.pop(StatusField.SCOPE_REFUSED_FINGERPRINTS, None)
        if not status.get(StatusField.REFUSED_KEY_VARIABLES):
            status.pop(StatusField.REFUSED_KEY_VARIABLES, None)
        if _status_count(status.get(StatusField.SCOPE_HELD)) <= 0:
            status.pop(StatusField.SCOPE_HELD, None)
        # scanning disabled: if recount or extra:
            # An APPEND's status carries only numbers, timestamps this module minted and fields
            # copied from the previous status.json, scrubbed when written: scrubbing again was one
            # of four full scrubs per `log()` (plan 1.3). New text arrives only through `extra` or
            # a drain's recount.
            # scanning disabled: status = default_scrub(status)
        if new_dead_letters:
            self._record_dead_letters(new_dead_letters)
        # Compact: `indent=` takes json's pure-Python encoder and every append rewrites this
        # file (review of #2055).
        write_text_atomic(
            self.status_file, json.dumps(status, separators=(",", ":")) + "\n", mode=0o600,
            sync=sync
        )
        return pending_count

    def _count_queue(self, known: dict | None) -> tuple[int, int, int, str | None, str | None]:
        """(pending, failed, pending bytes, `oldest_pending`, `oldest_awaited`) from the folders, parsing only
        ops ``known`` misses; what it parses joins ``known``, so a second recount under the lock parses only newer ops."""
        names = (
            sorted(n for n in os.listdir(self.ops_dir) if n.endswith(".json"))
            if self.ops_dir.exists()
            else []
        )
        # A big file's dead letter waits in its own `multipart/failed/` (`settle`): a dead letter all the same.
        failed_count = sum(self._count_dir(folder)[0] for folder in (self.failed_dir, self.multipart_failed_dir))
        pending_bytes = 0
        oldest = awaited = None
        has_awaited = False
        for index, name in enumerate(names):
            meta = (known or {}).get(name)
            if meta is None:
                try:
                    meta = _meta_of(json.loads((self.ops_dir / name).read_text()))
                except (OSError, json.JSONDecodeError, ValueError, AttributeError):
                    meta = (0, None, False)
                if known is not None:
                    known[name] = meta
            pending_bytes += meta[0]
            if index == 0:
                oldest = meta[1]
            if not has_awaited and not meta[2]:
                awaited, has_awaited = meta[1], True
        return len(names), failed_count, pending_bytes, oldest, awaited

    def write_status(self, **extra: Any) -> None:
        """status.json recounted: ops parsed before the append lock, so under it only newer ones are (T20)."""
        self._ensure()
        known = extra.pop("known", None)
        if known is None and extra.get("recount", True):
            known = {}
            self._count_queue(known)
            self.failed_run_finder.read_new_letters(self.status_file)

        def write() -> None:
            with file_lock(self.append_lock):
                self._write_status_locked(known=known, **extra)

        self._retry_if_folder_gone(write)

    @staticmethod
    def read_status(
        directory: str | Path | None = None,
        *,
        include_receipts: bool = True,
        credential_queues: bool = True,
        keep_idle_refusals: bool = False,
        should_follow_pause: bool = True,
        _pause: bool = True,
    ) -> QueueStatus | None:
        """Banner-grade counts, including the fenced delivery namespace and (``credential_queues``)
        every credential queue under this root. A queue holding no writes reads with no refusal and
        nothing held (`_forget_idle_refusals`), each judged on its own before any is folded in.
        ``keep_idle_refusals``: the file as written, for the drain, whose cooldowns count from
        those stamps. ``should_follow_pause`` False: a copied pause by its own marker, never its network-home
        source (`PauseMixin.is_paused`), for the SDK's own writer-side reads. ``_pause``: read the pause marker
        (outermost call only; folded queues' copy is never used)."""
        root = Path(directory).expanduser() if directory else default_dir()
        path = root / "status.json"
        rows, unreadable = [], []
        if _pause and not keep_idle_refusals:  # the outermost call reads the row files, once for every queue
            # Before the counts: landed in between, they are in those.
            is_every_queue = credential_queues and include_receipts and root.parent.name != CREDENTIAL_NAMESPACE
            rows, unreadable = read_unlanded_rows(root, is_every_queue=is_every_queue)
        try:
            status = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError, ValueError):
            status = None
        if isinstance(status, dict):
            status[StatusField.DISCARDED] = count_recent_discards(status)
            if not keep_idle_refusals:
                _forget_idle_refusals(status, root)
            status.update(_blocked_marker(status))
        if include_receipts and root.name != DELIVERY_NAMESPACE:
            child = Journal.read_status(root / DELIVERY_NAMESPACE, include_receipts=False, _pause=False)
            if child:
                status = dict(status or {})
                _fold_failed_runs(status, child)
                for field in _SUMMED_FROM_DELIVERY:
                    status[field] = int(status.get(field) or 0) + int(child.get(field) or 0)
                status.update(_older_block(status, child))
                status[StatusField.DELIVERY_PENDING] = int(child.get(StatusField.PENDING) or 0)
                status[StatusField.DELIVERY_FAILED] = int(child.get(StatusField.FAILED) or 0)
                status[StatusField.DELIVERY_PENDING_BYTES] = int(
                    child.get(StatusField.PENDING_BYTES) or 0
                )
                status[StatusField.DELIVERY_PAUSED] = (
                    _pause and _pause_marker(root / DELIVERY_NAMESPACE, should_follow=should_follow_pause) is not None
                )
                status[StatusField.DELIVERY_LAST_ERROR] = child.get(StatusField.LAST_ERROR)
                status[StatusField.AUTH_BLOCKED_SINCE] = status.get(
                    StatusField.AUTH_BLOCKED_SINCE
                ) or child.get(StatusField.AUTH_BLOCKED_SINCE)
        if root.name != DELIVERY_NAMESPACE:
            waiting = Journal.count_waiting(root)
            if waiting or status is not None:
                status = dict(status or {})
                status[StatusField.WAITING] = waiting
        if (
            include_receipts
            and credential_queues
            and root.name != DELIVERY_NAMESPACE
            and root.parent.name != CREDENTIAL_NAMESPACE
        ):
            # The credential queues (#2035) count toward the root's banner.
            for path in _credential_queue_dirs(root):
                child = Journal.read_status(path, include_receipts=True, _pause=False)
                if not child:
                    continue
                status = dict(status or {})
                # `held`: writes a drain set aside for a credential nothing here can send; a held
                # queue under an empty root is still a backlog.
                _fold_failed_runs(status, child)
                for field in _SUMMED_FROM_CREDENTIAL_QUEUES:
                    status[field] = int(status.get(field) or 0) + int(child.get(field) or 0)
                awaited = _get_older(get_oldest_awaited(status), get_oldest_awaited(child))
                oldest = _get_older(status.get(StatusField.OLDEST_PENDING), child.get(StatusField.OLDEST_PENDING))
                status[StatusField.OLDEST_PENDING] = oldest
                if awaited != oldest or StatusField.OLDEST_AWAITED in status:
                    status[StatusField.OLDEST_AWAITED] = awaited
                status.update(_older_block(status, child))
                status[StatusField.AUTH_BLOCKED_SINCE] = status.get(
                    StatusField.AUTH_BLOCKED_SINCE
                ) or child.get(StatusField.AUTH_BLOCKED_SINCE)
                child_refused = child.get(StatusField.REFUSED_FINGERPRINTS)
                if isinstance(child_refused, dict) and child_refused:
                    # A refused credential's queue is the one holding its writes: the root's banner
                    # must see it (`auth_blocked_since`).
                    parent_refused = status.get(StatusField.REFUSED_FINGERPRINTS) or {}
                    parent_scope = status.get(StatusField.SCOPE_REFUSED_FINGERPRINTS) or {}
                    child_scope = child.get(StatusField.SCOPE_REFUSED_FINGERPRINTS) or {}
                    merged = dict(parent_refused)
                    merged_scope: dict[str, str] = {}
                    for fp, at in child_refused.items():
                        merged[fp] = min(str(at), str(merged[fp])) if merged.get(fp) else at
                    for fp, at in merged.items():
                        in_parent_non_scope = fp in parent_refused and fp not in parent_scope
                        in_child_non_scope = fp in child_refused and fp not in child_scope
                        if (fp in parent_scope or fp in child_scope) and not in_parent_non_scope and not in_child_non_scope:
                            merged_scope[fp] = at
                    status[StatusField.REFUSED_FINGERPRINTS] = merged
                    if merged_scope:
                        status[StatusField.SCOPE_REFUSED_FINGERPRINTS] = merged_scope
                    else:
                        status.pop(StatusField.SCOPE_REFUSED_FINGERPRINTS, None)
                child_variables = child.get(StatusField.REFUSED_KEY_VARIABLES)
                if isinstance(child_variables, dict) and child_variables:
                    merged_variables = dict(status.get(StatusField.REFUSED_KEY_VARIABLES) or {})
                    for fp, names in child_variables.items():  # one ingest key, two jobs: what either needs
                        merged_variables[fp] = sorted({*merged_variables.get(fp, ()), *names}, reverse=True)
                    status[StatusField.REFUSED_KEY_VARIABLES] = merged_variables
                child_scope_held = _status_count(child.get(StatusField.SCOPE_HELD))
                if child_scope_held:
                    status[StatusField.SCOPE_HELD] = _status_count(status.get(StatusField.SCOPE_HELD)) + child_scope_held
                status[StatusField.LAST_ERROR] = status.get(StatusField.LAST_ERROR) or child.get(
                    StatusField.LAST_ERROR
                )
        status = _add_logged_rows(status, rows, unreadable)
        if status is not None and _pause:
            # From the marker, never status.json: a pause that ran out is over, whatever the last
            # status write saw.
            pause = _pause_in_effect(root, should_follow=should_follow_pause)
            status[StatusField.PAUSED] = pause is not None
            status[StatusField.PAUSED_UNTIL] = pause["until"] if pause else None
            if StatusField.DELIVERY_PAUSED in status:
                status[StatusField.DELIVERY_PAUSED] = bool(status[StatusField.DELIVERY_PAUSED] or pause)
        return status

from probe.sdk.delivery.outbox.drain.accounts import _read_records  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.adoption import _adoptions_path  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import CREDENTIAL_NAMESPACE  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import DELIVERY_NAMESPACE  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.journal import Journal  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.row_log.row_log import read_unlanded_rows  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import SCHEMA  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.paths import _credential_queue_dirs  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import _meta_of  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.pause import _pause_in_effect  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.pause import _pause_marker  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.paths import default_dir  # noqa: E402 -- pieces need each other; the front door loads this one first
