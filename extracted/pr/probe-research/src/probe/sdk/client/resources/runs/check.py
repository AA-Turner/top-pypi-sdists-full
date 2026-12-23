"""RunCheckMixin, Client's methods: check_run: assess a run's capture completeness (twin:
app/runs)."""

from __future__ import annotations
from ....artifact.kinds import KIND_LABEL_KEY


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
        ``inputs_decision``) and legacy gaps (a run captured before capture-core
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
        if not snapshot_rows and is_cut:
            snapshot_rows = self._list_kind(run_id, "code_snapshot")  # None: the read failed
        # A read that failed proves nothing either way: never missing, never verified complete.
        is_unread = snapshot_rows is None
        if snapshot_rows == []:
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
        snapshot_meta: dict = next(((item.get("meta") or {}) for item in snapshot_rows or []), {})
        pending = snapshot_meta.get("n_pending_upload")
        if isinstance(pending, int) and pending > 0:
            missing.append("pending_code_bytes")
        elif _is_archive_still_queued(snapshot_meta, artifacts):
            # Run open queues its code-bytes archive (non-blocking): until that upload lands as
            # a `code_bytes` row the bytes exist only in one machine's outbox.
            landed_rows = self._list_kind(run_id, "code_bytes") if is_cut else artifacts
            if landed_rows is None:
                is_unread = True
            elif _is_archive_still_queued(snapshot_meta, landed_rows):
                missing.append("pending_code_bytes")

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
        withheld, allowed = _get_held_files(self, run_id, snapshot_meta)
        if any(item["is_alerted"] for item in withheld):
            # D14 b: files held back as possible keys; each names the command that uploads it.
            advisories.append("withheld_files")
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
            elif base_commit and remote:
                # Captured while git referencing was live: only the probe tells a live reference from a dead one.
                verified = _snapshot.commit_on_remote(str(remote), str(base_commit))
                if not verified:
                    missing.append("unresolvable_code_reference")
            else:
                # Pre-0.26.3: no manifest to resolve against; say so rather than invent a pass or a failure.
                verified = False

        # I15d: data the server accepted and has not stored yet, or refused once it stored it.
        ingest = _read_run_ingest(self, run_id)
        if missing:
            state = "incomplete"
        elif verify and verified and not is_unread:
            state = "complete"
        else:
            state = "unverified"
        return {
            "run_id": run_id,
            "state": state,
            "missing": missing,
            "local_only_artifacts": failed_uploads,
            "verified_code_reference": verified,
            "advisories": advisories,
            # None: the server has no ingest queue for this team (nothing is ever pending there).
            "pending_points": None if ingest is None else int(ingest.get("pending_points") or 0),
            "refusals": [] if ingest is None else list(ingest.get("refusals") or []),
            # Why that data is not stored yet ("accepted 40 s ago; waiting 3 min: ..."); None
            # when nothing is pending or the server says nothing about it (an older one).
            "storing": _describe_storing(ingest),
            # Files the snapshot held back as possible keys (D14 b), and the held files let through and how.
            "withheld": withheld,
            "allowed": allowed,
            # The SDK the run's own process recorded with; None when the server does not know (or is older).
            "sdk_version": run.get("sdk_version"),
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
        edges = client.run_edges(run_id)
    except Exception:  # noqa: BLE001 -- unread is not unpinned
        return found
    pins = {
        (edge.get("meta") or {}).get("pin")
        for edge in edges or []
        if isinstance(edge, dict) and edge.get("relation") == "consumes"
    }
    found.extend(advisory for pin, advisory in _ADVISORY_PINS.items() if pin in pins)
    return found


def _get_held_files(client, run_id: str, snapshot_meta: dict) -> tuple[list[dict], list[dict]]:
    """``(withheld, allowed)`` from the code-snapshot row (D14 b, c rev). A held file with a complete capture row at
    its path was let through after the run (`probe run allow-file`); `meta.allowed` lists those `.probeallow`
    released at capture. ``is_alerted``: what the stderr warning and the chat alert name (content, an unfinished
    scan, a tracked file's name); an untracked `.env` is expected and listed only."""
    import shlex

    from ....capture import code as _snapshot
    from .allow_file import HELD_REASONS

    allowed = [
        {"path": item.get("path"), "how": item.get("how") or _snapshot.ALLOWED_BY_FILE}
        for item in snapshot_meta.get("allowed") or [] if isinstance(item, dict)
    ]
    held = [
        item for item in snapshot_meta.get("skipped") or []
        if isinstance(item, dict) and item.get("reason") in HELD_REASONS and not str(item.get("path")).startswith("<")
    ]
    if not held:
        return [], allowed
    try:
        names = _load_captured_names(client, run_id, [_snapshot.wire_name(str(item.get("path"))) for item in held])
    except Exception:  # noqa: BLE001 -- unread: every held file is still listed as held
        names = set()
    withheld: list[dict] = []
    for item in held:
        path = str(item.get("path"))
        if _snapshot.wire_name(path) in names:
            allowed.append({"path": path, "how": "allow-file"})
            continue
        withheld.append({
            "path": path,
            "held_because": _snapshot.describe_hold(item),
            "lines": list(item.get("lines") or []),
            "command": f"probe run allow-file {run_id} {shlex.quote(path)}",
            "is_alerted": item.get("found_in") in ("content", "scan_time") or bool(item.get("tracked")),
        })
    return withheld, allowed


#: Held files asked for by name, one read each; past this, one read of every capture row (a close's check stays short).
_NAMED_READS_MAX = 20


def _load_captured_names(client, run_id: str, names: list[str]) -> set[str]:
    """Which of ``names`` have a complete capture row on the run."""
    from ....run.readback.restore import capture_rows

    if len(names) > _NAMED_READS_MAX:
        return {row.get("name") for row in capture_rows(client, run_id)} & set(names)
    found: set[str] = set()
    for name in names:
        rows = client.list_run_artifacts(run_id, kind="code", name=name) or []
        if any((row.get("meta") or {}).get("capture") == "code-snapshot" and row.get("status") == "complete"
               for row in rows):
            found.add(name)
    return found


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


def _failed_uploads(artifacts: list[dict]) -> list:
    """References from a FAILED managed upload: a capture gap (an intentional one is not: meta.upload)."""
    return [
        item.get("id") or item.get("name")
        for item in artifacts
        if item.get("is_reference") and (item.get("meta") or {}).get("upload") == "failed"
    ]


def _is_archive_still_queued(snapshot_meta: dict, artifacts: list[dict]) -> bool:
    """The code-snapshot row says its archive was queued (run open), and no landed upload of
    THAT archive (its hash; a failed upload's reference row does not count) is in ``artifacts``.
    A row the capture backfill converted to per-file storage holds its bytes elsewhere.
    Twin: `app/runs/reads/reproduce.py` `_has_code_archive`."""
    from ....run.files.code_upload import CODE_STORAGE_ARTIFACTS

    code_bytes = snapshot_meta.get("code_bytes")
    if not isinstance(code_bytes, dict) or not code_bytes.get("queued"):
        return False
    if CODE_STORAGE_ARTIFACTS in (snapshot_meta.get("storage"), code_bytes.get("storage")):
        return False
    archive_sha256 = code_bytes.get("archive_sha256")
    if not isinstance(archive_sha256, str):
        return True  # no usable hash: no landed row can be shown to be it
    return not any(
        item.get("kind") == "code_bytes"
        and not item.get("is_reference")
        and item.get("status", "complete") == "complete"
        and item.get("content_hash") == archive_sha256
        for item in artifacts
    )
