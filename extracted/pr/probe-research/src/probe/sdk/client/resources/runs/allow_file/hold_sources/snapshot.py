"""SnapshotHolds: files held back by the code snapshot of a run an older Probe recorded, as a copy of every file (a run
of today: `changed_files.py`). One goes up as a file of that copy; the snapshot row is never rewritten, so that new
row IS the allow record (twin: app/files/artifacts)."""

from __future__ import annotations

import re
from typing import Any

from probe.generated.api_paths import RUN_ARTIFACTS

from .......generated.code_state import SNAPSHOT_ID_KEY
from .......generated.held_outputs import ALLOW_FILE, SKIPPED
from ..allow_line import save_allow_line
from ..hold_source import HELD_REASONS, HoldSource, LocalFile, RunHold, RunRecords, SentFile

#: The entry that counts the files past the list's end: not a file.
_MORE = re.compile(r"<\d+ more>")


class SnapshotHolds(HoldSource):
    has_alerts = True

    def fetch_holds(self, records: RunRecords, snapshot_meta: dict | None = None) -> list[RunHold]:
        entries: dict[Any, dict] = {}
        if SNAPSHOT_ID_KEY in (snapshot_meta if snapshot_meta is not None else records.load_code()):
            return []
        if snapshot_meta is not None:
            skipped = list_held_entries(snapshot_meta)
        else:
            manifest = records.load_code().get("manifest") or {}
            entries = {e.get("path"): e for e in manifest.get("entries") or [] if e.get("source") == "withheld"}
            # The rows also list what was held out of the upload (a path, the opt-in policy).
            rows = records.load_snapshot_rows()
            skipped = [*list_held_entries(manifest), *(item for row in rows for item in list_held_entries(row.get("meta") or {}))]
        left_out = find_left_out(records) if skipped else {}
        holds: dict[str, RunHold] = {}
        for item in skipped:
            entry = entries.get(item.get("path")) or {}
            size = item.get("size", entry.get("size"))
            hold = RunHold(
                self, item, item.get("sha256") or entry.get("sha256"), None if size is None else int(size),
                ended=SKIPPED if item.get("path") in left_out else None,
            )
            holds.setdefault(f"{hold.path}\0{hold.sha256 if item.get('sha256') else ''}", hold)
        return list(holds.values())

    def find_ended(self, client: Any, run_id: str, holds: list[RunHold]) -> list[str | None]:
        from ......capture import code as _snapshot

        files = _load_copied_files(client, run_id, [_snapshot.wire_name(hold.path) for hold in holds])
        names = {file["path"] for file in files}
        # A masked path went up under its real name: its digest tells.
        digests = {file["content_hash"] for file in files}
        return [
            ALLOW_FILE if _snapshot.wire_name(hold.path) in names or (_is_masked(hold) and hold.sha256 in digests) else hold.ended
            for hold in holds
        ]

    def is_path_of(self, hold: RunHold, root: str, rel: str) -> bool:
        from ......held_files import mask_path

        return mask_path(rel) == hold.path

    def send(self, client: Any, run_id: str, file: LocalFile, hold: RunHold, why: str) -> SentFile:
        from ......held_files import get_rule_names
        from ......run import upload_capture_file

        is_already_stored = upload_capture_file(
            client, run_id, file.root,
            {"path": file.rel, "sha256": file.sha256, "size": file.size, "mode": file.mode},
            kept_rules=get_rule_names(hold.record),
        )
        cancel_skip(client, run_id, hold, file)
        return SentFile(file.rel, is_already_stored=is_already_stored)

    def save_allowance(
        self, file: LocalFile, hold: RunHold, sent: SentFile, *, is_this_run_only: bool
    ) -> tuple[str | None, str | None]:
        return save_allow_line(file.root, file.rel, file.sha256, hold.record, is_this_run_only=is_this_run_only)


def list_held_entries(meta: dict) -> list[dict]:
    return [
        item for item in meta.get("skipped") or []
        if isinstance(item, dict) and item.get("reason") in HELD_REASONS and not _MORE.fullmatch(str(item.get("path")))
    ]


def find_left_out(records: RunRecords) -> dict[str, dict]:
    try:
        return records.find_skips()
    except Exception:  # noqa: BLE001 -- unread: every held file is still listed as held
        return {}


def cancel_skip(client: Any, run_id: str, hold: RunHold, file: LocalFile) -> None:
    """A file left out for good and then sent after all: a later one there is a new question."""
    from ......capture.outputs import make_ended_row

    if hold.ended == SKIPPED:
        ended = make_ended_row(hold.path, ALLOW_FILE, sha256=file.sha256, size=file.size)
        client.transport.post(RUN_ARTIFACTS.format(run_ref=run_id), ended)


def _is_masked(hold: RunHold) -> bool:
    return bool(hold.sha256) and "<" in hold.path


def _load_copied_files(client: Any, run_id: str, names: list[str]) -> list[dict]:
    """The files of the run's stored copy at ``names``, or all of them for a masked name."""
    from ......run.readback.old_copy import load_old_copy

    return load_old_copy(client, run_id, None if any("<" in name for name in names) else names).files
