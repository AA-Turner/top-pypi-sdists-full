"""RunCheckMixin, Client's methods: check_run: assess a run's capture completeness (twin:
app/runs)."""

from __future__ import annotations
from .....generated.code_state import (
    CHANGES_NOT_SAVED,
    CHANGES_UPLOADING,
    DIFF_MISSING,
    NOT_PUSHED,
    apply_diff_state,
    has_only_files_left_out,
    list_files_left_out,
)
from .....generated.held_outputs import ALLOW_FILE, MISSING_OUTPUTS, PENDING_OUTPUTS
from .....generated.run_totals import NO_TOTAL_STEPS, is_total_missing
from ....artifact.kinds import KIND_LABEL_KEY
from .allow_file import RunRecords, fetch_held_list, find_newest

#: Data the server refused: in `missing` when some is lost, else an advisory. Twin: `app/runs/reads/reproduce.py`.
REFUSED_DATA = "refused_data"
_LOST = "lost"

#: What the server adds to another warning's reason when the changes are lost too.
_LOST_WORDS = apply_diff_state({"state": NOT_PUSHED, "reason": None, "checked": None}, DIFF_MISSING)["reason"]


class RunCheckMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def check_run(self, run_id: str, *, verify: bool = False) -> dict:
        """Assess capture completeness from the bounded run bundle.

        Three verdicts, and the distinction is the point:

        * ``incomplete`` -- something is absent or provably unrecoverable.
        * ``unverified`` -- nothing is obviously absent. The default. It does NOT
          mean the run can be rebuilt.
        * ``complete`` -- earned only under ``verify=True``, either because the
          code record is self-contained (``n_git_referenced == 0``: every byte is
          on Probe, so there is nothing to resolve) or by resolving a legacy git
          reference against its remote.

        This used to answer ``complete`` for the first case's near-miss: a run
        whose code_snapshot artifact existed and pointed at a commit that lived
        nowhere. Seventeen runs read as captured for a week on the strength of a
        row being present. Counting rows is not the same as proving retrieval, so
        the cheap path no longer claims a word it has not earned.

        Runs captured since git referencing was retired cannot land in that hole
        at all -- their bytes are stored, not pointed at -- so ``verify`` on them
        costs nothing and never reports ``unresolvable_code_reference``. The
        network probe remains for the runs captured while it was live: one
        depth-1 fetch per DISTINCT (remote, commit), memoized, so auditing a
        project's runs is a few calls rather than one per run. Never called
        during a run: it cannot slow training or upload.

        ``advisories`` reports gaps that are surfaced but never flip the verdict:
        judgment calls a human makes on purpose (no ``notes``, no recorded
        ``inputs_decision``, no ``total_steps`` past step 0) and legacy gaps (a run captured before capture-core
        has no ``launch`` block at all; a launch block that recorded its own
        capture errors). ``missing`` remains the only input to ``state`` -- a
        launch block that EXISTS but is missing a slot (process/runtime/
        determinism) is a genuine capture failure and lands in ``missing``, not
        ``advisories``.
        """
        bundle = self.run_bundle(run_id)
        run = bundle.get("run", bundle)
        artifacts = bundle.get("artifacts", [])
        metadata = run.get("metadata") or {}
        missing: list[str] = []
        # env_ref (execution record) is the launch-capture signal (fold #7). On the
        # ingest path it is run.env_ref; on the interactive path it is metadata.env_ref.
        if not (run.get("env_ref") or metadata.get("env_ref")):
            missing.append("execution_record")
        # The bundle holds the newest `BUNDLE_ARTIFACT_LIMIT` artifacts: the open's code rows are a
        # run's oldest, so past a cut bundle they are asked for by kind (final review of #3792).
        is_cut = isinstance(bundle.get("artifact_total"), int) and bundle["artifact_total"] > len(artifacts)
        snapshot_rows: list[dict] | None = [item for item in artifacts if item.get("kind") == "code_snapshot"]
        if is_cut:  # what it holds may be an older snapshot's
            snapshot_rows = self._list_kind(run_id, "code_snapshot")  # None: the read failed
        # A read that failed proves nothing either way: never missing, never verified complete.
        is_unread, snapshot_row = snapshot_rows is None, None
        records = RunRecords(self, {"id": run_id, **run}, snapshot_rows)
        if snapshot_rows is not None:
            try:
                snapshot_row = records.find_snapshot_row()
            except Exception:  # noqa: BLE001 -- unread
                is_unread = True
        if snapshot_row is None and not is_unread:
            missing.append("code_snapshot_artifact")  # absent, not merely unread
        failed_uploads = _failed_uploads(artifacts)
        if verify and is_cut:
            # `complete` must see every failed upload, not only the bundle's newest
            # (convergence review of #3804): the whole inventory, or the verdict stays open.
            inventory = self._list_kind(run_id, None)
            if inventory is None:
                is_unread = True
            else:
                failed_uploads = _failed_uploads(inventory)
        if failed_uploads:
            missing.append("portable_artifact_bytes")

        # Free (the manifest summary rides on the meta): bytes nobody stored are as lost as a dead reference.
        snapshot_meta: dict = (snapshot_row or {}).get("meta") or {}
        pending = snapshot_meta.get("n_pending_upload")
        if isinstance(pending, int) and pending > 0:
            missing.append("pending_code_bytes")
        elif _is_archive_queued(snapshot_meta):
            # An older client's archive, queued as the run opened: until it lands its bytes are in one machine's outbox.
            has_landed = _has_old_archive(self, run_id, snapshot_meta["code_bytes"].get("archive_sha256"))
            if has_landed is None:
                is_unread = True
            elif not has_landed:
                missing.append("pending_code_bytes")

        code_state = run.get("code_state") if isinstance(run.get("code_state"), dict) else None
        missing.extend(_get_missing_diffs(code_state, snapshot_meta))

        advisories: list[str] = []
        launch = metadata.get("launch") or {}
        if not launch:
            # Pre-capture-core run: an advisory, not a verdict flip (else every old run reads incomplete).
            advisories.append("launch_context")
        else:
            for slot in ("process", "runtime", "determinism"):
                if not launch.get(slot):
                    missing.append(f"launch_{slot}")
            if launch.get("errors"):
                advisories.append("launch_errors")
        advisories.extend(_get_input_advisories(self, run_id, launch))
        held = fetch_held_list(self, records, snapshot_meta, should_list_added=True)
        outputs = _list_outputs(self, run_id, artifacts, is_cut)
        held.add_kept_outputs(outputs)
        pending_outputs = held.describe_pending()
        if pending_outputs is not None:
            missing.append(PENDING_OUTPUTS)
        missing_outputs = held.describe_missing()
        if missing_outputs is not None:
            missing.append(MISSING_OUTPUTS)
        if held.is_notable:
            # D14 b, FO-3: files held back as possible keys; each names the commands that settle it.
            advisories.append("withheld_files")
        if held.is_unread:
            advisories.append("withheld_files_unread")
        redacted = run.get("redacted_fields") or {}
        if redacted.get("count"):
            advisories.append("redacted_fields")  # stored as `<redacted>`: named, never a verdict flip
        n_lockfiles = snapshot_meta.get("n_lockfiles")
        if isinstance(n_lockfiles, int) and n_lockfiles == 0:
            advisories.append("no_lockfiles")
        if not any(a.get("kind") == "inputs_decision" for a in artifacts):
            advisories.append("inputs_decision")
        # A note FILE is stored as `other` with `meta.kind_label`; an unbackfilled row still says `note`.
        if not run.get("notes") and not any(
            a.get("kind") == "note" or (a.get("meta") or {}).get(KIND_LABEL_KEY) == "note"
            for a in artifacts
        ):
            advisories.append("notes")
        if is_total_missing(run):
            advisories.append(NO_TOTAL_STEPS)

        # I15d: data the server accepted and has not stored yet, or refused once it stored it.
        ingest = _read_run_ingest(self, run_id)
        refusals = [] if ingest is None else list(ingest.get("refusals") or [])
        if refusals:
            is_lost = any(refusal.get("verdict") == _LOST for refusal in refusals)
            (missing if is_lost else advisories).append(REFUSED_DATA)

        verified = None
        if verify and not missing:
            from ....capture import code as _snapshot

            base_commit = snapshot_meta.get("base_commit")
            remote = snapshot_meta.get("remote")
            n_git_referenced = snapshot_meta.get("n_git_referenced")
            # Typed and PRESENT, never defaulted: an absent key is a pre-0.26.3 run, unknown, never zero. An
            # OFFSITE (size) reference does not disqualify a run: it is part of a complete capture (DESIGN.md).
            self_contained = (
                isinstance(n_git_referenced, int)
                and not isinstance(n_git_referenced, bool)
                and n_git_referenced == 0
            )
            if self_contained:
                # Self-contained manifest: complete WITHOUT a network probe; a stale `base_commit` must not fail it.
                verified = True
            elif code_state is not None and (code_state.get("is_warning") or _has_unsaved_files(snapshot_meta, held.allowed)):
                # Git alone cannot rebuild it, and `code_state` says so: not proven complete, never a failure (D64).
                verified = False
            elif base_commit and remote:
                # Captured while git referencing was live: only the probe tells a live reference from a dead one.
                verified = _snapshot.commit_on_remote(str(remote), str(base_commit))
                if not verified:
                    missing.append("unresolvable_code_reference")
            else:
                # Pre-0.26.3: no manifest to resolve against; say so rather than invent a pass or a failure.
                verified = False

        if missing:
            state = "incomplete"
        elif verify and verified and not is_unread and not (held.is_notable or held.is_unread):
            state = "complete"
        else:
            state = "unverified"
        return {
            "run_id": run_id,
            "state": state,
            "missing": missing,
            # Whether git can rebuild the code, in words, and what to do when it cannot; None for an older run.
            "code_state": code_state,
            "local_only_artifacts": failed_uploads,
            "verified_code_reference": verified,
            "advisories": advisories,
            # None: the server has no ingest queue for this team (nothing is ever pending there).
            "pending_points": None if ingest is None else int(ingest.get("pending_points") or 0),
            # Each with the server's `verdict` and `note`; an older server sends neither.
            "refusals": refusals,
            # Why that data is not stored yet ("accepted 40 s ago; waiting 3 min: ..."); None
            # when nothing is pending or the server says nothing about it (an older one).
            "storing": _describe_storing(ingest),
            # Files the snapshot and the output sweep held back as possible keys, those let through and how, and
            # those left out for good (`probe run allow-file --skip`).
            "withheld": held.withheld,
            "allowed": held.allowed,
            "skipped": held.skipped,
            # Fields a secret check hid, and those kept as sent (`PROBE_KEEP_SECRETS`): each path and rule, never a
            # value. None: none, or an older server.
            "redacted_fields": run.get("redacted_fields"),
            # Archives that went up without a whole secret check, in one line; None when there is none.
            "partly_checked": _describe_partly_checked(outputs),
            # A machine still sends the run's output files, or died at it, in words; None: each that said it began is
            # done.
            "pending_outputs": pending_outputs,
            # Output files no machine will send any more, in words, with the commands that settle it; None: none.
            "missing_outputs": missing_outputs,
            # The SDK the run's own process recorded with; None when the server does not know (or is older).
            "sdk_version": run.get("sdk_version"),
            # Why it stores no hardware readings, when the server knows it (`old_sdk`); None: nothing to say.
            "hardware_gap": run.get("hardware_gap"),
        }

    def _list_kind(self, run_id: str, kind: str | None) -> list[dict] | None:
        """This run's own artifacts of ``kind``, asked of the server; for None all of them but the
        per-file code captures (never a failed upload, and thousands on a converted snapshot).
        None when the read failed, which says nothing about them (never "missing")."""
        from ....artifact.listing import read_artifact_rows

        try:
            if kind is None:
                rows = read_artifact_rows(
                    lambda query: self.transport.request(
                        "GET", f"/v1/runs/{run_id}/artifacts", params=query, idempotent=True
                    ),
                    {"include_captured": "false"},
                )
            else:
                rows = self.list_run_artifacts(run_id, kind=kind)
        except Exception:  # noqa: BLE001 -- unread is not absent
            return None
        return [item for item in rows if kind is None or item.get("kind") == kind]


#: Pin words on a `consumes` edge (`meta.pin`, server): a version word, or no version at all.
_ADVISORY_PINS = {"label": "label_inputs", "moving": "moving_inputs"}


def _get_input_advisories(client, run_id: str, launch: dict) -> list[str]:
    """`unresolved_inputs` (config lines that did not link, `launch.inputs_unresolved`), then
    `label_inputs` / `moving_inputs` (a used input pinned only by a version word, or by nothing).
    The edges are read only for a run that named config inputs; a failed read adds nothing.
    Twin: `app/runs/reads/reproduce.py`."""
    found: list[str] = []
    if launch.get("inputs_unresolved"):
        found.append("unresolved_inputs")
    if not launch.get("config_inputs"):
        return found
    try:
        edges = client.run_relations(run_id)
    except Exception:  # noqa: BLE001 -- unread is not unpinned
        return found
    pins = {
        (edge.get("meta") or {}).get("pin")
        for edge in edges or []
        if isinstance(edge, dict) and edge.get("relation") == "consumes"
    }
    found.extend(advisory for pin, advisory in _ADVISORY_PINS.items() if pin in pins)
    return found


def _get_missing_diffs(code_state: dict | None, snapshot_meta: dict) -> list[str]:
    """What the run's changes on top of its commit still lack. Twin: `app/runs/reads/reproduce.py`; the server reads
    each diff's row, a client its verdict in ``code_state``. One file left out is a warning there, never missing here."""
    if code_state is None:
        return []
    if code_state.get("state") == CHANGES_UPLOADING:
        return ["pending_code_diff"]
    reason = code_state.get("reason")
    if code_state.get("state") == CHANGES_NOT_SAVED:
        is_lost = not reason or not has_only_files_left_out(snapshot_meta)  # no reason: the server's own finding
    else:
        is_lost = _LOST_WORDS in str(reason or "")
    return ["code_diff"] if is_lost else []


def _has_unsaved_files(snapshot_meta: dict, allowed: list[dict]) -> bool:
    """A file sent after the run is on it, whatever the record says; one sent as a file of the run is not its code. Data the
    record has as a reference is no gap."""
    let_through = {item["path"] for item in allowed if item["how"] == ALLOW_FILE}
    return any(file.get("path") not in let_through for file in list_files_left_out(snapshot_meta))


def _read_run_ingest(client, run_id: str) -> dict | None:
    """The run read's `ingest` (I15d), asked only of a server that declares the queue (asked once per
    client); None when it serves none, a read failed, or ``client`` cannot ask."""
    from ....delivery.ops.ingest_queue import ASYNC_ACK_FEATURE

    ask, read = getattr(client, "supports_feature", None), getattr(client, "get_run", None)
    if ask is None or read is None:
        return None
    try:
        if not ask(ASYNC_ACK_FEATURE):
            return None
        ingest = (read(run_id) or {}).get("ingest")
    except Exception:  # noqa: BLE001 -- a failed read says nothing
        return None
    return ingest if isinstance(ingest, dict) else None


def _describe_storing(ingest: dict | None) -> str | None:
    if ingest is None or ingest.get("is_caught_up", True):
        return None
    from ....run.closing.stored import describe_storing

    return describe_storing(ingest) or None


def _list_outputs(client, run_id: str, artifacts: list[dict], is_cut: bool) -> list[dict]:
    """The run's output files: the bundle's, or asked for when it holds only the newest."""
    from ....capture.outputs import OUTPUT_PREFIX

    if is_cut:
        try:
            return client.list_run_artifacts(run_id, prefix=OUTPUT_PREFIX.rstrip("/")) or []
        except Exception:  # noqa: BLE001 -- the bundle's own rows still say what they know
            pass
    return artifacts


def _describe_partly_checked(outputs: list[dict]) -> str | None:
    """The output archives the job uploaded and could not check whole for secrets. Information only: the job does not
    say it (a big checkpoint is one at every save), and it never changes the verdict."""
    from .....generated.hold_reasons import quote_name

    from ....capture.outputs import PARTLY_CHECKED

    names = sorted(
        name for name, row in find_newest(outputs).items()
        if PARTLY_CHECKED.items() <= (meta := row.get("meta") or {}).items()
        and meta.get("inspected_sha256") in (None, row.get("content_hash"))  # None: it went up in parts, hashed later
    )
    if not names:
        return None
    count = "1 output archive" if len(names) == 1 else f"{len(names)} output archives"
    shown = ", ".join(quote_name(name) for name in names[:3])
    more = f" and {len(names) - 3} more" if len(names) > 3 else ""
    return f"{count} could not be checked whole for secrets: {shown}{more}"


def _failed_uploads(artifacts: list[dict]) -> list:
    """References from a FAILED managed upload: a capture gap (an intentional one is not: meta.upload)."""
    return [
        item.get("id") or item.get("name")
        for item in artifacts
        if item.get("is_reference") and (item.get("meta") or {}).get("upload") == "failed"
    ]


#: `meta.storage` of a snapshot that stored one row per file.
_STORED_AS_FILES = "artifacts"


def _is_archive_queued(snapshot_meta: dict) -> bool:
    """Whether this older client's row only says that its archive was queued: another row must show that it landed. Not
    for a run converted to one row per file. Twin: `app/files/artifacts/capture/old_copies/old_copies.py`."""
    code_bytes = snapshot_meta.get("code_bytes")
    if not isinstance(code_bytes, dict) or not code_bytes.get("queued"):
        return False
    return _STORED_AS_FILES not in (snapshot_meta.get("storage"), code_bytes.get("storage"))


def _has_old_archive(client, run_id: str, sha256: object) -> bool | None:
    """Whether the run holds that very archive; None when the read failed, which says nothing about it."""
    from ....run.readback.old_copy import load_old_copy

    if not isinstance(sha256, str):
        return False  # no usable hash: no archive can be shown to be it
    try:
        return any(archive.get("content_hash") == sha256 for archive in load_old_copy(client, run_id, paths=[""]).archives)
    except Exception:  # noqa: BLE001 -- unread is not absent
        return None
