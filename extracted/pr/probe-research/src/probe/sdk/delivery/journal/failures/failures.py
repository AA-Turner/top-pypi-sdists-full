"""parse the op folder once, quarantine what does not parse, sweep stale temps, and requeue or list dead letters."""

from __future__ import annotations

import errno
import json
import os
from pathlib import Path
import time

from probe.foundation.durable.durable import SYNC_NONE, file_lock, fsync_directory, now_iso, write_text_atomic
from probe.generated.units import BYTES_PER_MIB

#: Dead letters status.json remembers (plan 1.7), and how much of each error.
_RECENT_DEAD_LETTERS = 32
#: Op-file bytes whose parsed ops a journal keeps between drain passes (`Journal._scan_ops`):
#: about 4,300 one-point `log()` writes. Parsed, an op takes 4-7x its file size; uncapped,
#: 20k queued one-point ops held 58 MB in a long-lived exporter on the training node, with
#: this cap 12.4 MB (5,000 twenty-point ops: 8.2 MB). Ops past it are parsed again each pass.
SCAN_CACHE_MAX_BYTES = 2 * BYTES_PER_MIB


#: A dead letter's read failing with one of these is this process's state (no file handle
#: left, a signal), not the file's: it is not counted torn.
_READ_LATER_ERRNOS = frozenset({errno.EMFILE, errno.ENFILE, errno.EINTR, errno.EAGAIN, errno.ENOMEM})


class FailuresMixin:
    """Part of Journal: its methods run with `self` the Journal; fold_parts() copies them into Journal."""

    def quarantine_corrupt(self) -> int:
        """Move unparseable op files to failed/ so they stay VISIBLE. Silently skipping them
        (codex) let status count files the drain never saw: the worker exited 'empty' while the
        banner re-kicked it forever. Quarantined files keep their names: they count as failed in
        status.json while the (parse-skipping) readers ignore them. The queue is parsed OUTSIDE the
        append lock (plan 1.9); only the corrupt files are re-checked under it
        (`quarantine_paths`).
        """
        ops, corrupt = self._scan_ops()
        return self.quarantine_paths(corrupt, known=op_meta(ops))

    def _scan_ops(
        self, stamps: dict | None = None
    ) -> tuple[list[tuple[Path, dict]], list[Path]]:
        """ONE parse of ``ops/``, taken outside every lock: the ops in FIFO order and the paths
        that did not parse (for `quarantine_paths`). Op files appear by atomic rename, so one that
        does not parse is corrupt, not half-written. One vanished between listing and read was
        delivered or moved by someone else and is skipped. ``stamps`` gets each parsed op's
        (inode, size, mtime): how a pass that let go of the drain lock tells an op another drain
        changed (#3618).
        """
        if not self.ops_dir.exists():
            return [], []
        ops: list[tuple[Path, dict]] = []
        corrupt: list[Path] = []
        # Plan 1.6 review: a worker delivering one run while another sits in backoff re-scanned
        # the parked run's ops every pass; at 20k parked ops that held a core for the whole
        # outage. An op file unchanged since the last pass (same inode, size, mtime) and not
        # attempted by the drain (`_scan_forget`) is not parsed again. Only the first
        # `SCAN_CACHE_MAX_BYTES` of op files are kept: the cache outlives the pass and unbounded
        # held 58 MB at 20k ops.
        cache = self.__dict__.setdefault("_scan_cache", {})
        seen: dict = {}
        kept = 0
        for name in sorted(n for n in os.listdir(self.ops_dir) if n.endswith(".json")):
            path = self.ops_dir / name
            try:
                stat = os.stat(path)
                stamp = (stat.st_ino, stat.st_size, stat.st_mtime_ns)
                cached = cache.get(name)
                if cached is not None and cached[0] == stamp:
                    op = cached[1]
                else:
                    op = json.loads(path.read_text())
                if kept + stat.st_size <= SCAN_CACHE_MAX_BYTES:
                    seen[name] = (stamp, op)
                    kept += stat.st_size
                if stamps is not None:
                    stamps[name] = stamp
                ops.append((path, op))
            except FileNotFoundError:
                continue
            except (OSError, json.JSONDecodeError, ValueError):
                corrupt.append(path)
        self._scan_cache = seen
        return ops, corrupt

    def _scan_forget(self, name: str) -> None:
        """The drain is about to attempt this op (it may change it in memory): the next pass reads
        it from disk again."""
        cache = self.__dict__.get("_scan_cache")
        if cache is not None:
            cache.pop(name, None)

    def quarantine_paths(self, paths: list[Path], *, known: dict | None = None) -> int:
        """Move the given op files to failed/ if they STILL do not parse, re-checking only them
        under the append lock. ``known`` (from `op_meta`) lets the status recount skip re-parsing
        the rest."""
        if not paths:
            return 0
        moved = 0
        torn: list[dict] = []
        with file_lock(self.append_lock):
            for path in paths:
                try:
                    json.loads(path.read_text())
                    continue  # parses now: not ours to move
                except FileNotFoundError:
                    continue
                except (OSError, json.JSONDecodeError, ValueError):
                    os.replace(path, self.failed_dir / path.name)
                    moved += 1
                    # What a power cut leaves of an op `log()` had not yet fsynced (plan T6): no
                    # run id survives in it, so it is counted, never attributed to a run.
                    torn.append(
                        make_dead_letter(
                            None,
                            op_id=path.name.rsplit("-", 1)[-1][: -len(".json")],
                            error="torn: an empty or unparseable op file (a power cut?)",
                            reason=RefusalReason.TORN.value,
                        )
                        | {UNREPORTED: True}  # the worker's next pass counts it (D1)
                    )
            if moved:
                fsync_directory(self.failed_dir)
                fsync_directory(self.ops_dir)
                self._write_status_locked(known=known, torn_delta=moved, new_dead_letters=torn)
        return moved

    def read_failed(self) -> tuple[list[tuple[Path, dict]], int]:
        """The dead letters in failed/ (as `failed()`) and how many files there are torn (empty,
        unparseable or unreadable for good: what a power cut leaves, plan T6, and what
        `quarantine_paths` moves here as torn), in one pass over a folder nothing caps. Counted
        from the files, not status.json's `torn` tally, which an older SDK's status rewrite
        drops (review of #3785, I11)."""
        try:
            names = sorted(name for name in os.listdir(self.failed_dir) if name.endswith(".json"))
        except OSError:
            return [], 0
        letters: list[tuple[Path, dict]] = []
        torn = 0
        for name in names:
            path = self.failed_dir / name
            try:
                letters.append((path, json.loads(path.read_text())))
            except FileNotFoundError:
                continue  # gone meanwhile
            except OSError as exc:
                if exc.errno not in _READ_LATER_ERRNOS:
                    torn += 1  # unreadable for good (EACCES, EIO): as `quarantine_paths` counted it
            except ValueError:
                torn += 1
        return letters, torn

    def sweep_stale_temps(self, *, older_than: float = 3600.0) -> int:
        """Remove ``.<name>.<uuid>.tmp`` siblings `write_text_atomic` left when a writer was killed
        mid-write, once older than an hour (a live write lasts milliseconds). Blob staging has its
        own sweep in `gc_blobs`. Never raises."""
        removed = 0
        cutoff = time.time() - older_than
        for directory in (self.ops_dir, self.failed_dir, self.dir):
            try:
                names = [n for n in os.listdir(directory) if n.startswith(".") and n.endswith(".tmp")]
            except OSError:
                continue
            for name in names:
                try:
                    path = directory / name
                    if path.stat().st_mtime < cutoff:
                        path.unlink()
                        removed += 1
                except OSError:
                    continue
        return removed

    def clear_auth_block(self) -> None:
        """Forget a recorded auth block (after re-login / explicit retry) so the wake-on-enqueue
        drainer spawns again (codex: nothing cleared it, so delivery stayed stopped forever after
        one 401)."""
        for child in self.namespaces()[1:]:
            child.clear_auth_block()
        self.write_status(
            auth_blocked_since=None,
            refused_fingerprints={},
            scope_refused_fingerprints={},
            refused_key_variables={},
            held=0,
            close_held=0,
            scope_held=0,
            held_at=None,
        )
        from ...outbox.lease import WAKE_NAME

        try:  # a worker sleeping on held runs looks again now (outbox_worker._wake_stamp)
            write_text_atomic(self.dir / WAKE_NAME, now_iso() + "\n", mode=0o600)
        except OSError:
            pass

    def set_aside_http(self, method: str, path: str, body: dict | None, *, sent: SentWrite,
                       exc: BaseException) -> dict:
        """Keep a live write that may have landed and that nothing keeps single if sent again (D1 rule 5:
        its route is not keyed, the server is not known to key it, or its body is over the keyed cap) as
        a dead letter with its body, set aside as the drain sets one aside (`KeyNotKept`): never sent by
        itself, `probe outbox retry` sends it once a person has checked it is not there. Returns the
        dead letter's record. ``body``: prepared (`Client.write`)."""
        _refuse_after_removal()
        path = routes.unplaced_experiment_path(path)
        kind = KEYED_HTTP if is_covered(method, path) else "http"
        op = self._base_op(kind, routes.run_ref_of(path), path=path, op_id=sent.op_id)
        sent_bytes = getattr(exc, "sent_body_bytes", None)
        if kind != KEYED_HTTP:
            cause = "Probe keeps no key for its route"
        elif isinstance(sent_bytes, int) and sent_bytes > MAX_KEYED_BODY_BYTES:
            cause = f"its {sent_bytes}-byte body is over the 1 MiB Probe keys"
        else:
            cause = "this Probe server is not known to keep its key"
        # As the drain words its own (`KeyNotKept`): what to do first, the server's answer last and short.
        error = (f"KeyNotKept: {get_set_aside_text(op['op_id'], cause)}. {method} {path}: "
                 f"{str(sent.error or '')[:80]}")
        op.update({"method": method, "path": path, "body": body, "attempts": 1, "last_error": error,
                   FIRST_SENT_KEY: sent.sent_at, KEY_EXPIRED_KEY: True})
        if kind == KEYED_HTTP:
            op["idempotency_key"] = sent.key
        from probe.sdk.delivery.ops.awaited import can_name_scope

        if can_name_scope(path):
            # As a queued one (T9.13): a create set aside is what later writes naming its slug wait for.
            from probe.sdk.delivery.ops.awaited import stamp_awaited

            stamp_awaited(self, op)
        letter = make_dead_letter(op, error=error, reason=errors.KEY_NOT_KEPT, exc=exc)
        # Bounded as a `log()` append is (`AppendLockBusy`): a wedged lock never hangs a training thread.
        return self._save_dead_letter(op, letter, is_bounded=True)

    def _save_dead_letter(self, op: dict, letter: dict, *, is_bounded: bool) -> dict:
        """Write ``op`` straight to `failed/` with its record (``letter``), for the worker's next pass to report, as a
        waiting upload's letter (D1). ``is_bounded``: wait for the append lock as a `log()` append does, else however
        long it takes. Returns ``letter``."""
        self._ensure()

        def write() -> None:
            with (self._lock_append_bounded() if is_bounded else file_lock(self.append_lock)):
                path = self.failed_dir / self._op_filename(op["op_id"])
                write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
                remember_failed_run(path, op)
                fsync_directory(self.failed_dir)
                self._write_status_locked(new_dead_letters=[{**letter, UNREPORTED: True}])

        self._retry_if_folder_gone(write)
        return letter

    def set_aside_unsendable(self, method: str, path: str, body: dict | None, refused: errors.UnsendableName) -> dict:
        """Keep a write whose artifact name Probe refuses (T2) as a dead letter, never sent: the old spool's
        (`import_spool`), written before the name check. Built as `append_http` builds it (`_build_http_op`: its key,
        its binding to a queued create), so `probe outbox rename` lists it and requeues it under a name Probe takes;
        nothing resends it by itself (`_get_scheduled_at`). Its error and record say why, never the name, which stays
        in its body only: they reach the stall report. Waits for the append lock however long, as the import does.
        Returns its record."""
        from probe.sdk.delivery.journal.append import _prepare_http_body
        from probe.sdk.delivery.ops.classify import _redact

        _refuse_after_removal()
        path = routes.unplaced_experiment_path(path)
        prepared = _prepare_http_body(method, path, body)
        body, validation_error = prepared if prepared is not None else (body, None)
        op = self._build_http_op(method, path, body, validation_error=validation_error, is_admitted=True)
        error = _redact(f"UnsendableName: artifact {refused.problem}")
        op["last_error"] = error
        letter = make_dead_letter(op, error=error, reason=RefusalReason.INVALID_REQUEST, exc=refused)
        return self._save_dead_letter(op, letter, is_bounded=False)

    def retry_failed(
        self, op_id: str | None = None, *, run_ref: str | None = None, waits_for_run: str | None = None,
        should_restart_clock: bool, keep_reason: str | None = None,
    ) -> int:
        """Requeue dead letters (one op, one run's, those waiting for a run that has landed, or all). Files keep their
        names, so a retried op re-enters at its original FIFO position. A letter set aside because it may already be
        in Probe (`key_expired`) moves only when ``op_id`` names it: a retry of many would resend it blind.

        ``should_restart_clock``: whether its 7 days of automatic retries (`FIRST_REFUSED_KEY`, D8) start again. Only a
        person's requeue restarts them (`probe outbox retry`, `probe sync --project`, its run landing, which removes
        what it was refused for); a resend no person asked for (a slug lookup, a resumed delivery) keeps them.
        ``keep_reason``: these writes now keep their text (`probe outbox retry --keep-secrets`)."""
        children_moved = sum(
            child.retry_failed(op_id, run_ref=run_ref, waits_for_run=waits_for_run,
                               should_restart_clock=should_restart_clock, keep_reason=keep_reason)
            for child in self.namespaces()[1:]
        )
        with file_lock(self.append_lock):
            moved = self._retry_failed_locked(op_id, run_ref=run_ref, waits_for_run=waits_for_run,
                                              should_restart_clock=should_restart_clock, keep_reason=keep_reason)
        return moved + children_moved

    def _retry_failed_locked(self, op_id: str | None, *, run_ref: str | None, waits_for_run: str | None,
                             should_restart_clock: bool, keep_reason: str | None = None) -> int:
        """`retry_failed` for this queue alone, under its append lock (held by the caller)."""
        moved = 0
        if waits_for_run is not None and op_id is None and run_ref is None:
            moved += self._move_back_uploads_waiting_for(waits_for_run, should_restart_clock=should_restart_clock)
        for path, op in self._read_dir(self.failed_dir):
            if op_id is not None and op.get("op_id") != op_id:
                continue
            if op_id is None and op.get(KEY_EXPIRED_KEY):
                # May already be in Probe with no key to keep a resend single: sent again only by
                # a retry naming it, after a person checked (`get_set_aside_text`).
                continue
            if run_ref is not None and op.get("run_ref") != run_ref:
                continue
            if waits_for_run is not None and op.get(WAITS_FOR_RUN_KEY) != waits_for_run:
                continue
            if ("first_failed_at" in op or AUTO_RETRY_KEY in op or NOTE_REFUSAL_KEY in op or KEY_EXPIRED_KEY in op
                    or SETTING_REFUSAL_KEY in op or PAGE_REFUSAL_KEY in op or WAITS_FOR_RUN_KEY in op
                    or CREATE_DISCARDED_KEY in op or SHAPE_REFUSAL_KEY in op or FIRST_REFUSED_KEY in op
                    or RENAME_PENDING_KEY in op or keep_reason is not None):
                # Another try: the transient budget's clock restarts, or an op dead-lettered by the budget would
                # be dead-lettered again by its first failure. Its automatic retries' count starts again too (their
                # 7 days only for a person, `should_restart_clock`), and a note change's refusal is forgotten (a failure
                # before its handler runs must not leave it never retried).
                op.pop("first_failed_at", None)
                op.pop(AUTO_RETRY_KEY, None)
                _set_first_refusal_kept(op, should_restart_clock)
                op.pop(NOTE_REFUSAL_KEY, None)
                forget_setting_refusal(op)
                op.pop(PAGE_REFUSAL_KEY, None)
                op.pop(SHAPE_REFUSAL_KEY, None)
                op.pop(RENAME_PENDING_KEY, None)
                op.pop(WAITS_FOR_RUN_KEY, None)
                op.pop(CREATE_DISCARDED_KEY, None)
                if op.pop(KEY_EXPIRED_KEY, None):
                    # A person resends a write past its key life: their decision, so its clock restarts.
                    op.pop(FIRST_SENT_KEY, None)
                if keep_reason is not None:
                    keep_text_on_retry(op, keep_reason)
                write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
            os.replace(path, self.ops_dir / path.name)
            moved += 1
        if moved:
            fsync_directory(self.ops_dir)
            fsync_directory(self.failed_dir)
            self._write_status_locked()
            self._record_dead_letters()
        return moved

    def _move_back_uploads_waiting_for(self, waits_for_run: str, *, should_restart_clock: bool) -> int:
        """Big files set aside with ``waits_for_run``'s refused create, back to their own queue with their staged
        copy (#6897 R2). Under the append lock, as the gc of staged copies reads these letters."""
        from probe.sdk.artifact.storage_handlers import multipart

        moved = 0
        for path, op in multipart.list_letters_waiting_for_run(self):
            if op.get(WAITS_FOR_RUN_KEY) != waits_for_run:
                continue
            for key in ("first_failed_at", AUTO_RETRY_KEY, WAITS_FOR_RUN_KEY):
                op.pop(key, None)
            _set_first_refusal_kept(op, should_restart_clock)
            write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
            os.replace(path, multipart.ops_dir(self) / path.name)
            moved += 1
        if moved:
            # As the main queue's moves: the rename reaches the disk before the caller reports it (#38).
            fsync_directory(multipart.ops_dir(self))
            fsync_directory(multipart.failed_dir(self))
        return moved

    @property
    def dead_letters_file(self) -> Path:
        return self.dir / "dead_letters.json"

    def recent_dead_letters(self) -> list[dict]:
        """The newest `_RECENT_DEAD_LETTERS` reported dead letters plus every one the worker has not
        counted yet (`{run_ref, op_id, error, status}`, errors
        redacted at the source) for a training process to say so while it runs (plan 1.7). Their
        own file, written only by the drain and the dead-letter commands: in status.json every
        append re-read and rewrote them (review of #2055: 15 KB, 179 -> 511 us)."""
        try:
            records = json.loads(self.dead_letters_file.read_text())
        except (OSError, ValueError):
            return []
        return [r for r in records if isinstance(r, dict)] if isinstance(records, list) else []

    def take_unreported_dead_letters(self) -> list[dict]:
        """The dead letters written outside a drain's settle (a waiting upload, a torn file) that
        no worker pass has reported yet, each ONCE, whichever process or Journal wrote them (D1): their
        records carry `UNREPORTED` in `dead_letters.json`. Returned without the flag; the caller
        passes them back as ``new_dead_letters`` in the same status write, under the append lock,
        and the flag-free copy replaces the flagged record (`_record_dead_letters`)."""
        return [
            {key: value for key, value in record.items() if key != UNREPORTED}
            for record in self.recent_dead_letters()
            if record.get(UNREPORTED) is True
        ]

    def _record_dead_letters(self, new: list[dict] | None = None, *, sync: str = SYNC_NONE) -> bool:
        """Append ``new`` and forget entries whose op is no longer a dead letter (retried or
        discarded). Under the append lock. A record for an op already kept replaces it (the newest
        wins: a drain's report clears the waiting room's `UNREPORTED` this way); one naming no op
        is never merged. Returns whether the file was written: a caller that must not go on past an
        unsaved record checks it (`auto_retries._count_given_up`); the rest let it be best effort."""
        try:
            # A big file's letter waits in `multipart/failed/` (`settle`): its record stays as long.
            present = {
                name for folder in (self.failed_dir, self.multipart_failed_dir) if folder.exists()
                for name in os.listdir(folder) if name.endswith(".json")
            }
        except OSError:
            present = None
        merged: list[dict | None] = []
        at: dict[str, int] = {}
        for record in self.recent_dead_letters() + [r for r in new or [] if isinstance(r, dict)]:
            op_id = record.get("op_id")
            if op_id:
                if str(op_id) in at:
                    merged[at[str(op_id)]] = None
                at[str(op_id)] = len(merged)
            merged.append(record)
        kept = [record for record in merged if record is not None]
        if present is not None:
            # A record names its op, not its file: keep those whose op id still names a file in
            # either folder (the name ends in "-<op_id>.json").
            ids = {name.rsplit("-", 1)[-1][: -len(".json")] for name in present}
            kept = [r for r in kept if str(r.get("op_id")) in ids]
        # The cap keeps the newest reported records but never an `UNREPORTED` one: dropped before the
        # worker's pass, its loss was never counted (D1). Nor a given-up count: dropped while its letter
        # kept its key, the next look would count it again (`COUNTED_AT_GIVE_UP_KEY`). Still bounded:
        # each names a file in failed/.
        def is_pinned(record: dict) -> bool:
            return record.get(UNREPORTED) is True or record.get(COUNTED_AT_GIVE_UP_KEY) is True

        reported = [r for r in kept if not is_pinned(r)]
        recent = {id(r) for r in reported[-_RECENT_DEAD_LETTERS:]}
        kept = [r for r in kept if is_pinned(r) or id(r) in recent]
        try:
            if kept:
                write_text_atomic(
                    self.dead_letters_file,
                    json.dumps(kept, separators=(",", ":")) + "\n",
                    mode=0o600,
                    sync=sync,
                )
            else:
                self.dead_letters_file.unlink(missing_ok=True)
        except OSError:
            return False
        return True


def _set_first_refusal_kept(op: dict, should_restart_clock: bool) -> None:
    """A dead letter going back in line: its 7 days (`FIRST_REFUSED_KEY`) start again at its next refusal, or are
    kept through it (`KEEPS_FIRST_REFUSAL_KEY`) when no person asked for the resend."""
    if should_restart_clock or FIRST_REFUSED_KEY not in op:
        op.pop(FIRST_REFUSED_KEY, None)
        op.pop(KEEPS_FIRST_REFUSAL_KEY, None)
    else:
        op[KEEPS_FIRST_REFUSAL_KEY] = True


from probe.sdk.delivery.ops.ops import CREATE_DISCARDED_KEY, FIRST_SENT_KEY, KEY_EXPIRED_KEY, KEYED_HTTP, NOTE_REFUSAL_KEY, PAGE_REFUSAL_KEY, RENAME_PENDING_KEY, SETTING_REFUSAL_KEY, SHAPE_REFUSAL_KEY, WAITS_FOR_RUN_KEY, SentWrite, forget_setting_refusal, get_set_aside_text, keep_text_on_retry, op_meta  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.failed_runs import remember_failed_run  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.dead_letters import UNREPORTED, RefusalReason, make_dead_letter  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.auto_retries import AUTO_RETRY_KEY, COUNTED_AT_GIVE_UP_KEY, FIRST_REFUSED_KEY, KEEPS_FIRST_REFUSAL_KEY  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk import errors, routes  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.foundation.idempotency import MAX_KEYED_BODY_BYTES, is_covered  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.append import _refuse_after_removal  # noqa: E402 -- pieces need each other; the front door loads this one first
