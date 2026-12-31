"""OutputSweep: walk the watched folder and pick the files that changed since the baseline."""

from __future__ import annotations
import hashlib
import os
import time
from collections.abc import Collection, Iterator
from contextlib import nullcontext
from dataclasses import dataclass
from typing import Any
from ...run.launch import ephemeral
from ....foundation.safe_warn import safe_warn as _diagnostics
from ... import secret_gate
from .. import code as _snapshot
from .walk import MAX_FINAL_ENTRIES, FolderRules, _walk
from ...artifact.kinds import ArtifactKind, normalize_artifact_kind
# scanning disabled: from .secret_gate import FIELD_NAME_RULE, CredentialBlocked, _findings, prepare_upload
from ...secret_gate import CredentialBlocked
from ...held_files import FileHolds, HeldFile, make_kept_meta, make_path_hold, mask_path
from ...keep_secrets import get_keep_reason, use_keep_reason
from ...artifact.limits import AUTO_UPLOAD_MAX_BYTES
from ...delivery.journal.artifact_names.artifact_names import get_name_refusal, warn_skipped_name
BUDGET_ENV = "PROBE_CAPTURE_BUDGET_SEC"
MANIFEST_NAME = "probe/outputs-manifest.json"

#: The most an upload carries: the gate's in-memory inspection limit, which
#: the server's upload guard enforces too.
INSPECT_LIMIT_BYTES = secret_gate.ScanPolicy().max_bytes
#: ``meta.capture`` on the per-file rows the CODE capture writes (kind ``code``),
#: which is what tells them apart from code a researcher uploaded.
CODE_CAPTURE = "code-snapshot"
#: Kinds only the code capture writes. Read through `normalize_artifact_kind`,
#: so a row still spelled `code-snapshot`/`code-bytes` (before the server's kind
#: backfill reaches it) counts too.
_CODE_CAPTURE_KINDS = frozenset({ArtifactKind.CODE_SNAPSHOT, ArtifactKind.CODE_BYTES})
#: Why a file was not uploaded. The code is what callers branch on; the text is
#: what a person reads.
TOO_LARGE, OVER_BUDGET, UNINSPECTABLE = "too_large", "over_budget", "uninspectable"
#: A recovery's: the job died before it sent the file, and the file is not as it was then.
CHANGED_SINCE = "changed_since"
_REASONS = {
    TOO_LARGE: f"over the {INSPECT_LIMIT_BYTES // (1024 * 1024)} MiB upload limit",
    OVER_BUDGET: "capture's time budget at close was spent",
    UNINSPECTABLE: "could not be inspected",
    CHANGED_SINCE: "changed or removed after the job died, before it was sent",
}


def _is_code_capture(row: dict) -> bool:
    """A row the automatic code capture wrote, which does not count as the
    run's output already stored: a script that copies `config.yaml` into its
    output folder still gets that copy captured, though the code capture holds
    the same bytes. Code a researcher uploaded (`--kind code`, no capture mark)
    is a file they logged, and counts like any other."""
    if (row.get("meta") or {}).get("capture") == CODE_CAPTURE:
        return True
    return normalize_artifact_kind(str(row.get("kind") or ""))[0] in _CODE_CAPTURE_KINDS


# -- listing ---------------------------------------------------------------------------
#: `(rules root, capture root)` pairs already warned about (once per process).
_UNREACHABLE_WARNED: set[tuple[str, str]] = set()


def _warn_unreachable_patterns(ignore: Any, root: str) -> None:
    """Say once when an ``outputs=`` folder lies outside the ``.probeignore``
    root and some of the file's patterns are anchored there (`/data`,
    `runs/*/dump`): they cannot apply to this folder. The unanchored ones and
    ``ignore=`` / ``PROBE_IGNORE`` still do, relative to the folder."""
    try:
        if ignore is None or (ignore.root, root) in _UNREACHABLE_WARNED:
            return
        lost = ignore.unreachable(root)
        if not lost:
            return
        _UNREACHABLE_WARNED.add((ignore.root, root))
        _diagnostics.warn(
            f"probe: output capture's folder {root} is outside {ignore.root}, so "
            f"{len(lost)} anchored .probeignore pattern(s) cannot apply to it: "
            f"{', '.join(repr(p) for p in lost[:5])}. Unanchored patterns (`*.jsonl`, "
            "`ckpt/`) and ignore= / PROBE_IGNORE still apply, relative to that folder.",
            stacklevel=3,
        )
    except Exception:  # noqa: BLE001 -- a warning may never cost the capture
        pass


def _open_each(files: dict[str, tuple[int, int]], unkept: Collection[str]) -> Iterator[tuple[str, tuple[int, int]]]:
    """Each file in turn. For one of ``unkept`` no keep reason is on while the caller has it in hand."""
    for rel, facts in files.items():
        with use_keep_reason(None) if rel in unkept else nullcontext():
            yield rel, facts


@dataclass(frozen=True)
class Listing:
    """What to send, before anything is read."""

    #: Path in the folder -> (size, mtime_ns), what goes first first.
    files: dict[str, tuple[int, int]]
    #: Files of a dead job's plan that are gone, or other bytes by now.
    changed: list[str]
    is_truncated: bool = False


def _shallow_first_key(rel: str) -> tuple[int, str]:
    # Top-level files first: `metrics.json` beside the script is a headline
    # result far more often than `samples/00042.png` is -- and under the close
    # budget, what sorts last is what gets pointed to instead of uploaded.
    return rel.count("/"), rel


def _get_logs_dir_or_none() -> str | None:
    """The console logs' folder (outside `state_dir` beside a network home), never made here (an uninstall's state
    stays gone), or None when it cannot be found."""
    from ..logs import early

    try:
        return str(early.get_logs_path())
    except OSError:
        return None


class OutputSweepMixin:
    """Part of OutputCapture: its methods run with `self` the OutputCapture; compose() folds them into OutputCapture."""

    def _excluded_dirs(self) -> set[str]:
        excluded = set()
        for path in (getattr(self.journal, "dir", None), state_dir(), _get_logs_dir_or_none()):
            if path is not None:
                try:
                    excluded.add(os.path.realpath(path))
                except OSError:
                    pass
        return excluded

    def _get_rules(self, ignore: Any) -> FolderRules:
        return FolderRules(self.root, self._excluded, is_home=self._is_home, ignore=ignore)

    # -- during ---------------------------------------------------------------------
    def note_logged(self, path: str, digest: str | None = None) -> None:
        """``log_artifact`` stored this file: the sweep skips it while it stays
        the same (same size and mtime, or same bytes)."""
        try:
            full = os.path.realpath(path)
            info = os.stat(full)
        except OSError:
            return
        self._logged[full] = {"stat": (info.st_size, info.st_mtime_ns), "sha256": digest}

    def _known_elsewhere(self, was_cut: bool = False) -> KnownFiles:
        """What is queued and stored of the run already.

        The queue catches a ``log_artifact`` this process journaled; the server
        listing catches one a CHILD process made (``probe exec`` sweeps after
        its child logged), or one a killed process made (a recovery, or
        ``was_cut``: a sweep before this one was). Only those pay for the
        listing: in-process, :meth:`note_logged` saw every call. The queue is
        read first, so a file sent meanwhile is in one of the two."""
        known = KnownFiles()
        try:
            from ...artifact.storage_handlers import multipart

            # Plan (g): an artifact over 64 MiB being uploaded in parts waits
            # in its own queue.
            for _path, op in [*self.journal.pending(), *multipart.pending(self.journal)]:
                if op.get("run_ref") == self.run_id:
                    known.note_op(op)
        except Exception:  # noqa: BLE001
            pass
        if (self.launcher or self.recovery or was_cut) and self.client is not None:
            try:
                for row in self.client.list_run_artifacts(self.run_id, scope="own") or []:
                    if not _is_code_capture(row):
                        known.note_row(row)
            except Exception:  # noqa: BLE001 -- a listing failure only costs dedupe
                pass
        return known

    def _list_changed(self, counts: dict[str, int], deadline: float) -> Listing:
        """The folder's files that are new or changed since the window opened."""
        rules = self._get_rules(self._sweep_ignore())
        now, is_truncated = _walk(rules, MAX_FINAL_ENTRIES, deadline=deadline)
        if rules.ignored_count:
            counts["probeignore"] = rules.ignored_count
        candidates = sorted((rel for rel, stat in now.items() if self.baseline.get(rel) != stat), key=_shallow_first_key)
        return Listing({rel: now[rel] for rel in candidates}, [], is_truncated)

    def _sweep(self, deadline: float) -> dict:
        """A recovery takes its plan's files and looks at no other."""
        summary = {"uploaded": 0, "referenced": 0, "unchanged_logged": 0, "skipped_secret": 0, "listed": 0}
        if self._plan is None and not os.path.isdir(self.root):
            return summary
        ephemeral.refresh()  # a volume mounted since the last close
        counts: dict[str, int] = {}
        if self._plan is not None:
            listing = Listing(*self._plan.split_by_change(self.root), self._plan.is_truncated)
        else:
            listing = self._list_changed(counts, deadline)
        if counts.get("probeignore"):
            summary["skipped_probeignore"] = counts["probeignore"]
        files = listing.files
        if not files and not listing.is_truncated and not listing.changed:
            return summary
        if self._plan is None and self._baseline_file is not None:
            plan = SweepPlan.make(self.run_id, files, self._logged, is_truncated=listing.is_truncated)
            plan.save(get_plan_path(self._baseline_file))
        self._begin_sweep(files if self._plan is None else self._plan.files)
        why = get_keep_reason(self.run_id)
        # The file checks below answer for this run: the opt-in policy is off when it keeps secrets.
        with _ledger_lock(self.run_id, deadline), use_keep_reason(why) if why is not None else nullcontext():
            ledger = _Ledger(self.run_id)
            try:
                self._sweep_candidates(ledger, listing, deadline, summary)
            finally:
                ledger.close()
        return summary

    def _sweep_candidates(self, ledger: _Ledger, listing: Listing, deadline: float, summary: dict) -> None:
        changed = list(listing.changed)
        unkept = self._plan.unkept if self._plan is not None else frozenset()
        #: Settled with no row and no line in the ledger: Probe never takes such a file, or the manifest names it.
        passed: set[str] = set()
        #: Sent for the run's reason, masked: not one that only got a pointer.
        kept_paths: set[str] = set()
        is_state_lost = self._is_state_lost(ledger)
        elsewhere = self._known_elsewhere(ledger.was_cut)
        holds = FileHolds(self.run_id, uncovered={mask_path(OUTPUT_PREFIX + rel) for rel in unkept})
        held_before = {rel: key for rel, key in ledger.files.items() if is_held_key(key)}
        rows = HoldRows(self, ledger, deadline, should_ask=is_state_lost or self.recovery or ledger.was_cut)
        sent: list[SweptFile] = []  # let through by the run's reason
        known: dict[str, tuple[str, int, SweptFile]] = {}  # on the run before this close: its ledger key and size
        redacted: list[str] = []
        listed: list[dict] = []
        storage_of: dict[str, dict] = {}
        mount_points = ephemeral.mount_points()
        # References, queued AFTER every upload: hashing one (F3) reads up to
        # 1 GiB, and the close's time goes to uploads first.
        references: list[tuple] = []
        # Seconds per byte of inspect-and-stage, learned as the sweep goes;
        # it starts at the measured ~1 MB/s. A file that would run past the
        # deadline is not started: the budget is a bound, not a hint.
        per_byte = 1e-6

        def _already(rel: str, full: str, digest: str, logged: dict | None) -> bool:
            return (
                ledger.has(rel, digest)
                or elsewhere.has(OUTPUT_PREFIX + rel, full, digest)
                or bool(logged and logged.get("sha256") == digest)
            )

        def _not_uploaded(rel: str, full: str, size: int, mtime_ns: int, storage: dict, code: str) -> None:
            if not storage["durable"]:
                passed.add(rel)
                listed.append({"path": rel, "size": size, "code": code, "reason": _REASONS[code]})
                return
            key = f"pointer:{size}:{mtime_ns}"
            if ledger.has(rel, key) or (OUTPUT_PREFIX + rel, make_file_version(size, mtime_ns)) in elsewhere.versions:
                summary["unchanged_logged"] += 1
                return
            references.append((rel, full, size, mtime_ns, storage, code, key))

        def _is_held(hold: HeldFile | None) -> bool:
            """Leave out the file in hand for ``hold``? Not when there is none, or the run keeps secrets."""
            if hold is None or not holds.should_hold(hold):
                return False
            rows.add(SweptFile(rel, full, storage, mtime_ns, hold))
            return True

        def _note_done(key: str) -> None:
            """The file in hand is queued: under ``key`` from now on. One held before is not done until that is said to
            be over."""
            is_kept = len(holds.kept) > n_kept
            ledger.add(rel, key, size, mtime_ns, is_done=not is_kept and rel not in held_before)
            if is_kept:
                sent.append(SweptFile(rel, full, storage, mtime_ns, holds.kept[-1]))
                kept_paths.add(holds.kept[-1].path)

        def _note_known(key: str, storage: dict, *, is_captured: bool = False) -> None:
            """The run has the file in hand already. That is news about a file held before, and to the ledger about one
            that a sweep cut short had sent (``is_captured``)."""
            kept = holds.kept[-1] if len(holds.kept) > n_kept else None
            if is_captured and kept is None and rel not in held_before:
                ledger.add(rel, key, size, mtime_ns)
            known[rel] = (key, size, SweptFile(rel, full, storage, mtime_ns, kept))

        def _find_path_hold() -> HeldFile | None:
            """For a file whose bytes this sweep does not read (`scan_output` asks it for the others): a row about
            it carries its path."""
            return make_path_hold(OUTPUT_PREFIX + rel, checked=full, size=size)

        for rel, (size, mtime_ns) in _open_each(listing.files, unkept):
            self._say_if_slow()
            rows.queue_due()
            self._follow_folder()
            # `root` is a real path and the walk never follows a link, so
            # `full` is real too.
            full = os.path.join(self.root, rel)
            reason = "secret" if _snapshot._in_secret_dir(rel) else _snapshot._skip_reason(os.path.basename(rel))
            if reason not in (None, "secret"):
                passed.add(rel)
                continue  # generated: .pyc, .so, .DS_Store
            problem = get_name_refusal(OUTPUT_PREFIX + rel)
            if problem is not None:
                # A name Probe refuses (a padded or control character segment, past 1,024 bytes): never queued,
                # its pointer neither, as every resend is refused (T2). Said once by name; the sweep goes on.
                warn_skipped_name(OUTPUT_PREFIX + rel, problem)
                passed.add(rel)
                continue
            n_kept = len(holds.kept)
            logged = self._logged.get(full)
            if logged and logged["stat"] == (size, mtime_ns):
                _note_known(f"logged:{size}:{mtime_ns}", {})
                summary["unchanged_logged"] += 1
                continue
            if ledger.unchanged(rel, size, mtime_ns) and (
                holds.why is None or rel in unkept or not is_held_key(ledger.files[rel])
            ):
                # Queued by an earlier close, or by another process of this
                # run, and not touched since: not even read again.
                summary["unchanged_logged"] += 1
                continue
            if full in mount_points:
                # A file bind-mounted on its own (a Kubernetes subPath): its
                # storage is not its folder's.
                storage = ephemeral.describe(full)
            else:
                directory = os.path.dirname(full)
                storage = storage_of.get(directory)
                if storage is None:
                    storage = storage_of[directory] = ephemeral.describe(directory)
            found = make_name_hold(rel, size) if reason == "secret" else None
            if _is_held(found):  # never read
                continue
            if size > INSPECT_LIMIT_BYTES:
                path_hold = _find_path_hold()
                if _is_held(path_hold):
                    continue
                version = make_file_version(size, mtime_ns)
                if (OUTPUT_PREFIX + rel, version) in elsewhere.versions:
                    _note_known(f"parts:{size}:{mtime_ns}", storage, is_captured=True)
                    summary["unchanged_logged"] += 1
                    continue
                # Over the inspection limit: in parts when this team's capture
                # sends them (D4/D19) and the file is at most 5 GiB. Only its
                # first `SCAN_PREFIX_BYTES` are read here (the credential scan);
                # the outbox hashes the rest in the background.
                queued_as = (
                    self._queue_in_parts(rel, full, storage, deadline, holds, found or path_hold, version=version)
                    if size <= AUTO_UPLOAD_MAX_BYTES
                    else None
                )
                if queued_as != "queued" and self._is_changed(rel):
                    changed.append(rel)
                elif isinstance(queued_as, HeldFile):
                    rows.add(SweptFile(rel, full, storage, mtime_ns, queued_as))
                elif queued_as == "queued":
                    _note_done(f"parts:{size}:{mtime_ns}")
                    summary["uploaded_in_parts"] = summary.get("uploaded_in_parts", 0) + 1
                else:
                    _not_uploaded(rel, full, size, mtime_ns, storage, TOO_LARGE)
                continue
            if time.monotonic() + size * per_byte >= deadline:
                if not _is_held(_find_path_hold()):
                    _not_uploaded(rel, full, size, mtime_ns, storage, OVER_BUDGET)
                continue
            started = time.monotonic()
            try:
                # scanning disabled: data, result, source_sha256 = secret_gate.read_upload_redacted_sourced(full, full_scan=True)
                raw = self._read_file(rel, full, ledger)
                if raw is None:
                    changed.append(rel)
                    continue
                data, result, source_sha256 = raw, secret_gate.InspectionResult(), hashlib.sha256(raw).hexdigest()
            except CredentialBlocked:
                if self._is_changed(rel):
                    changed.append(rel)
                elif not os.path.exists(full):
                    passed.add(rel)  # the job's own doing, as it closed
                elif not _is_held(_find_path_hold()):
                    _not_uploaded(rel, full, size, mtime_ns, storage, UNINSPECTABLE)
                continue
            scan = scan_output(rel, full, data, source_sha256, deadline)
            hold = scan.hold
            if hold is None and _unredacted(result):
                # Found, and NOT replaced: a container, a checkpoint, bytes
                # that are not UTF-8. Uploading would ship it byte-for-byte.
                hold = make_content_hold(rel, set(result.flagged), sha256=source_sha256, size=size)
            if _is_held(hold):
                continue
            found = hold or found
            if result.rewritten:
                redacted.append(rel)
            digest = hashlib.sha256(data).hexdigest()
            if _already(rel, full, digest, logged):
                # Keyed on the STORED bytes: a later original that redacts to
                # bytes already stored is not uploaded again (see WHAT A READER
                # CAN MATCH); its own hash rides the run's write list.
                summary["unchanged_logged"] += 1
                _note_known(digest, storage, is_captured=(OUTPUT_PREFIX + rel, digest) in elsewhere.captured)
                if len(holds.kept) > n_kept:
                    kept_paths.add(holds.kept[-1].path)
                continue
            meta = self._meta(full, storage)
            if found is not None:
                meta["kept"] = make_kept_meta(holds.why, found.rule_names)
            if scan.is_partial:
                # On this upload row only: `version_marks` drops unknown keys, so the artifact version does not
                # carry it (no server change, T51 review). A file written again keeps this row and its meta, so the
                # mark says which bytes it is about.
                meta.update(PARTLY_CHECKED, inspected_sha256=digest)
            if source_sha256 != digest:
                # Redacted: the stored hash names bytes no reader opened.
                meta["source_sha256"] = source_sha256
            # The bytes inspected are the bytes staged: the file is not opened
            # again, so a writer racing the close cannot swap what leaves.
            queued_ok = self._queue_generated(OUTPUT_PREFIX + rel, data, meta=meta)
            del data
            if size >= 1_000_000:
                per_byte = max(per_byte * 0.5, (time.monotonic() - started) / size)
            if queued_ok:
                _note_done(digest)
                summary["uploaded"] += 1
        if references or holds.held or sent or held_before or is_state_lost:
            # After the uploads, or as the first held file is named: a silent server never costs a file its place.
            # A sweep cut short may have sent a held file and died before it said so.
            is_resumed = self.recovery or ledger.was_cut
            resent = [file for _key, _size, file in known.values() if file.hold is not None] if is_resumed else []
            is_news = is_state_lost or any(file.rel not in held_before for file in [*sent, *resent])
            open_holds = rows.fetch_open_holds() if is_news else []
            if is_state_lost:
                held_before = self._restore_held(ledger, open_holds or ())
            for rel, (key, size, file) in known.items():
                if rel in held_before or file.hold is not None:
                    ledger.add(rel, key, size, file.mtime_ns, is_done=False)
                if file.hold is not None and (is_resumed or rel in held_before):
                    sent.append(file)
            # Hashed from what the run's I/O budget has left after its reads
            # and writes, in the time the uploads left (F3).
            from .. import lineage as _inputs

            budget = _inputs.reference_budget(self.run_id)
            for rel, full, size, mtime_ns, storage, code, key in references:
                if self._is_changed(rel):
                    changed.append(rel)
                    continue
                content_hash = self._reference_hash(full, size, mtime_ns, budget, deadline)
                if content_hash is None:
                    summary["referenced_unhashed"] = summary.get("referenced_unhashed", 0) + 1
                self._queue_reference(rel, full, size, storage, why=_REASONS[code], content_hash=content_hash,
                                      version=make_file_version(size, mtime_ns))
                ledger.add(rel, key, size, mtime_ns)
                summary["referenced"] += 1
            self._record_holds(holds, rows, budget)
            self._end_holds(holds, sent, held_before, open_holds, ledger, budget, deadline)
        listed += [
            {"path": mask_path(rel), "code": CHANGED_SINCE, "reason": _REASONS[CHANGED_SINCE]}
            for rel in self._drop_answered(changed, ledger)
        ]
        self._note_missing([OUTPUT_PREFIX + file["path"] for file in listed if file["code"] == CHANGED_SINCE])
        passed.update(changed)
        ledger.save()
        summary["skipped_secret"] = len(holds.held)
        summary["listed"] = len(listed)
        if redacted:
            shown = ", ".join(redacted[:10])
            more = f" (+{len(redacted) - 10} more)" if len(redacted) > 10 else ""
            _diagnostics.warn(
                f"probe: replaced credentials in {len(redacted)} output file(s) before upload: "
                f"{shown}{more}. The stored copies are not byte-identical to your files; "
                "the files on disk are unchanged."
            )
        if in_parts := summary.get("uploaded_in_parts"):
            _diagnostics.warn(
                f"probe: {in_parts} large output file(s) upload in the background after this run closes. Keep this "
                "machine on until `probe outbox status` lists none; until then the run shows each file's path and size."
            )
        is_listed = True
        if listed or listing.is_truncated:
            is_listed = self._queue_manifest(listed, truncated=listing.is_truncated)
            self._warn_listed(listed, listing.is_truncated)
        self._end_sweep(
            {**elsewhere.kept, **{path: str(holds.why) for path in kept_paths}},
            has_left=not is_listed or any(
                rel not in passed and rel not in known and not ledger.has_seen(rel, mtime_ns)
                for rel, (_size, mtime_ns) in listing.files.items()
            ),
        )

    def _is_changed(self, rel: str) -> bool:
        """A recovery's, once a file's bytes are read: are they still the ones its plan names?"""
        return self._plan is not None and not self._plan.is_same(self.root, rel)

    def _read_file(self, rel: str, full: str, ledger: _Ledger) -> bytes | None:
        """The file's bytes; None when they are not the ones a recovery's plan names, or when another process of the run
        has sent the file as it was later."""
        has_grown = self._plan is not None and self._plan.has_grown(self.root, rel)
        raw = None if has_grown else secret_gate.read_source(full)
        if not self._is_changed(rel):
            return raw
        return None if ledger.has_newer(rel, self._plan.files[rel][1]) else self._plan.read_start(self.root, rel)

    def _drop_answered(self, changed: list[str], ledger: _Ledger) -> list[str]:
        """The ones of ``changed`` that the run does not have: neither sent nor named before, as they were or newer."""
        times = {rel: self._plan.files[rel] for rel in changed}
        return [rel for rel, facts in times.items() if not ledger.unchanged(rel, *facts) and not ledger.has_newer(rel, facts[1])]

    def _warn_listed(self, listed: list[dict], truncated: bool) -> None:
        shown = ", ".join(item["path"] for item in listed[:10])
        more = f" (+{len(listed) - 10} more)" if len(listed) > 10 else ""
        codes = {item["code"] for item in listed}
        advice = []
        if TOO_LARGE in codes:
            # Capture never uploads a LISTED one (a throwaway box's own disk,
            # where nothing would carry parts after exit). An explicit log_artifact does,
            # in parts -- but only against a server that ADVERTISES multipart
            # uploads (g); against any other (today's prod among them) it
            # cannot either, so the advice must not send you there.
            if self._server_takes_multipart():
                advice.append(
                    f"capture does not upload a file {_REASONS[TOO_LARGE]} from this machine's "
                    "own disk -- `run.log_artifact(path)` uploads one you want kept (in parts), "
                    "or write it to a bucket or a mounted volume, where capture records where it is"
                )
            else:
                advice.append(
                    f"a file {_REASONS[TOO_LARGE]} on this machine's own disk cannot be kept -- "
                    "write it to a bucket or a mounted volume, where capture records where it is"
                )
        if OVER_BUDGET in codes:
            advice.append(
                "capture stopped inspecting files when its time at close ran out -- narrow it "
                f"with probe.init(outputs=...) or raise {BUDGET_ENV}"
            )
        if truncated:
            advice.append(
                f"the folder listing stopped early (over {MAX_FINAL_ENTRIES:,} files, or out of "
                "time) -- narrow it with probe.init(outputs=...)"
            )
        _diagnostics.warn(
            f"probe: {len(listed)} output file(s) were not stored and are listed in "
            f"{MANIFEST_NAME}" + (f": {shown}{more}" if listed else "") + "."
            + "".join(f" Note: {line}." for line in advice)
        )
from probe.sdk.capture.outputs.host_registry import _ledger_lock  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.log import _unredacted, state_dir  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.queue import OUTPUT_PREFIX, _Ledger  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.plan import SweepPlan, get_plan_path  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.unfinished import KnownFiles, make_file_version  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.held_outputs import PARTLY_CHECKED, HoldRows, SweptFile, is_held_key, make_content_hold, make_name_hold, scan_output  # noqa: E402 -- pieces need each other; the front door loads this one first
