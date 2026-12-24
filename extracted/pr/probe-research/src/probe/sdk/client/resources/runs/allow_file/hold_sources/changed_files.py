"""ChangedFileHolds: files held out of the diff of a run whose code is a commit and a diff. One goes up as its own patch,
one more `code_diff` of that snapshot (`../changed_file.py`); that row IS the allow record (twin: app/files/artifacts)."""

from __future__ import annotations

import os
from typing import Any

from .......generated.code_state import NOT_CHECKABLE, NOT_CHECKED_IN_TIME, POSSIBLE_KEY, SNAPSHOT_ID_KEY
from .......generated.held_outputs import ALLOW_FILE, SKIPPED
from ...... import errors
from ......capture.code.diff import HeldFilePatch
from ..allow_line import save_allow_line
from ..changed_file import (
    build_patch, clear_warning, find_repository, find_repository_root, load_allowed_paths, store_patch,
)
from ..hold_source import (
    HoldSource, LocalFile, RunHold, RunRecords, SentFile, make_changed_error, make_not_landed_error, to_tree_path,
)
from .snapshot import cancel_skip, find_left_out, list_held_entries


class ChangedFileHolds(HoldSource):
    has_alerts = True
    can_be_elsewhere = False  # its patch is made at the path that was held

    def fetch_holds(self, records: RunRecords, snapshot_meta: dict | None = None) -> list[RunHold]:
        """The files of the snapshot the run's record names. With no diff nothing of the code is stored (no commit, or one
        somebody named for a copy), so nothing is held back either: the run's code state says that."""
        row = {"meta": snapshot_meta} if snapshot_meta is not None else records.find_snapshot_row()
        meta = (row or {}).get("meta") or {}
        if not meta:
            return self._list_recorded(records)
        if SNAPSHOT_ID_KEY not in meta or not meta.get("tree_id"):
            return []
        entries = list_held_entries(meta)
        left_out = find_left_out(records) if entries else {}
        return [
            RunHold(self, entry, entry.get("sha256"), entry.get("size"), snapshot=row,
                    ended=SKIPPED if entry.get("path") in left_out else None)
            for entry in entries
        ]  # fmt: skip

    def _list_recorded(self, records: RunRecords) -> list[RunHold]:
        """The held files by the run's record alone: the snapshot's row waits for its diffs' uploads, and a machine that
        is gone never sends it."""
        code = records.load_code()
        if SNAPSHOT_ID_KEY not in code or not code.get("tree_id"):
            return []
        entries = [entry for file in code.get("changed_files") or [] if (entry := _describe_recorded(file)) is not None]
        left_out = find_left_out(records) if entries else {}
        return [
            RunHold(self, entry, None, entry.get("size"), is_uploading=True, ended=SKIPPED if entry["path"] in left_out else None)
            for entry in entries
        ]

    def find_ended(self, client: Any, run_id: str, holds: list[RunHold]) -> list[str | None]:
        row = holds[0].snapshot if holds else None
        sent = load_allowed_paths(client, run_id, row["meta"][SNAPSHOT_ID_KEY]) if row is not None else set()
        return [ALLOW_FILE if hold.path in sent else hold.ended for hold in holds]

    def list_places(self, path: str, cwd: str) -> list[tuple[str, str]]:
        """From the repository's root, as `probe run check` lists it: ``path`` as it reads in ``cwd``, then at the root."""
        root = find_repository_root(cwd)
        found, problem = [], None
        for start in dict.fromkeys((cwd, root)):
            try:
                found.append((root, to_tree_path(os.path.join(start, os.path.expanduser(path)), root)))
            except errors.BadArgument as exc:
                problem = exc
        if not found and problem is not None:
            raise problem
        return found

    def is_path_of(self, hold: RunHold, root: str, rel: str) -> bool:
        from ......held_files import mask_path

        return mask_path(rel) == hold.path

    def has_bytes_of(self, hold: RunHold, file: LocalFile) -> bool | None:
        """git may store other line endings than the disk has, and the run recorded the file as git stores it."""
        if hold.is_uploading:  # its row says which bytes were held
            raise make_not_landed_error()
        same = super().has_bytes_of(hold, file)
        if same is not False:
            return same
        patch = build_patch(file, hold.snapshot["meta"])
        if hold.sha256 is not None:
            return patch.sha256 == hold.sha256
        return None if patch.size == hold.size else False

    def send(self, client: Any, run_id: str, file: LocalFile, hold: RunHold, why: str) -> SentFile:
        from ......held_files import get_rule_names, make_kept_meta

        path = file.rel if "<" in hold.path else hold.path
        patch = build_patch(file, hold.snapshot["meta"])
        if not _is_checked_file(patch, file, hold):
            raise make_changed_error(run_id, path, patch.size, hold)
        kept = make_kept_meta(why, get_rule_names(hold.record))
        is_already_stored = store_patch(client, run_id, hold.snapshot["meta"][SNAPSHOT_ID_KEY], path, patch.packed,
                                        listed_as=hold.path, kept=kept)  # fmt: skip
        clear_warning(client, run_id, hold.snapshot, hold.path)
        cancel_skip(client, run_id, hold, file)
        return SentFile(path, is_already_stored=is_already_stored, sha256=patch.sha256, size=patch.size)

    def save_allowance(
        self, file: LocalFile, hold: RunHold, sent: SentFile, *, is_this_run_only: bool
    ) -> tuple[str | None, str | None]:
        root, rel, _folder, _commit = find_repository(file, hold.snapshot["meta"])
        return save_allow_line(root, rel, sent.sha256, hold.record, is_this_run_only=is_this_run_only)


def _is_checked_file(patch: HeldFilePatch, file: LocalFile, hold: RunHold) -> bool:
    """The patch reads the file from disk again: is it still the one that was checked against the hold (``file``)?"""
    if hold.sha256 is not None:
        return patch.sha256 == hold.sha256
    if hold.size is not None and hold.size not in (patch.size, file.size):
        return False
    # git may store other bytes than the disk has: then the disk must still have the ones that were checked.
    return patch.sha256 == file.sha256 or LocalFile.read(file.root, file.rel).sha256 == file.sha256


def _describe_recorded(file: Any) -> dict[str, Any] | None:
    """A changed file of the record as the snapshot's `skipped` would list it; None for one no check held."""
    from ......held_files import HeldFile, HoldCause

    if not isinstance(file, dict) or not isinstance(file.get("path"), str):
        return None
    causes = {POSSIBLE_KEY: HoldCause.CONTENT, NOT_CHECKABLE: HoldCause.POLICY, NOT_CHECKED_IN_TIME: HoldCause.SCAN_TIME}
    cause = causes.get(str(file.get("not_saved")))
    if cause is None:
        return None
    # Nothing but a key file's name makes one optional: a `.env` git was never told of.
    is_named = cause is HoldCause.CONTENT and file.get("is_optional") is True
    return HeldFile(file["path"], HoldCause.NAME if is_named else cause, size=file.get("size_bytes")).to_record()
