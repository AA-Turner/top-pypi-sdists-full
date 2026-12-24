"""SentFiles: why each held file of a run was sent anyway, and who sent it, from the rows that hold their bytes
(`meta.kept`, and the server's `kept_by`; twin: app/files/artifacts). An output's own hold says it first (`add_reason`):
two machines may each have held a file of one name."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ......generated.code_state import CODE_DIFF_KIND, SNAPSHOT_ID_KEY, SUBMODULE_PATH_KEY, get_listed_path
from ......generated.held_outputs import ALLOW_FILE, KEEP_SECRETS
from .hold_source import RunRecords


class SentFiles:
    """The rows of one run with a `meta.kept`, and its snapshot ``snapshot_id``."""

    def __init__(self, rows: list[dict], snapshot_id: str | None) -> None:
        from .....held_files import mask_path

        self._files: dict[str, dict] = {}
        #: A held code file's own diff by its path, and each repository's by its folder ("": the run's own).
        self._file_diffs: dict[str, dict] = {}
        self._repository_diffs: dict[str, dict] = {}
        for row in sorted(rows, key=lambda row: str(row.get("created_at") or "")):  # sent again: the last one counts
            meta = row.get("meta") or {}
            if row.get("status") != "complete" or row.get("is_reference") or not _get_kept(row):
                continue
            if row.get("kind") != CODE_DIFF_KIND:
                self._files[mask_path(str(row.get("name")))] = row
            elif meta.get(SNAPSHOT_ID_KEY) != snapshot_id:
                continue
            elif (path := get_listed_path(meta)) is not None:
                self._file_diffs[path] = row
            else:
                self._repository_diffs[str(meta.get(SUBMODULE_PATH_KEY) or "")] = row

    @classmethod
    def fetch(cls, records: RunRecords, snapshot_meta: dict) -> SentFiles:
        """What cannot be read leaves its files with no reason, never an error."""
        try:
            rows = records.fetch_kept_rows()
        except Exception:  # noqa: BLE001 -- said as not known
            rows = []
        return cls(rows, snapshot_meta.get(SNAPSHOT_ID_KEY))

    def add_reasons(self, items: list[dict]) -> None:
        """`why` and `sent_by`, where known, to each of the held list's ``items`` (`path`, `how`) with no `sent_by` yet."""
        from .....capture.code import ALLOWED_BY_FILE
        from .....held_files import PINNED_WHY

        for item in items:
            if not item.get("sent_by"):
                row = self._find_row(str(item.get("path")), item.get("how"))
                add_reason(item, row, PINNED_WHY if row and item.get("how") == ALLOWED_BY_FILE else None)

    def list_added(self, known: list[dict]) -> list[dict]:
        """The files somebody added with `--keep-secrets`, beside the ``known`` ones: no capture held them."""
        from .....capture.outputs import OUTPUT_PREFIX

        outputs = {path for item in known if (path := str(item.get("path"))).startswith(OUTPUT_PREFIX)}
        return [
            add_reason({"path": path, "how": KEEP_SECRETS}, row) for path, row in self._files.items() if path not in outputs
        ]

    def _find_row(self, path: str, how: str | None) -> dict:
        from .....capture.outputs import OUTPUT_PREFIX

        row = self._file_diffs.get(path)
        if row is None and path.startswith(OUTPUT_PREFIX):
            row = self._files.get(path)
        if row is None and how != ALLOW_FILE:  # it went up in its repository's diff
            folders = [folder for folder in self._repository_diffs if not folder or path.startswith(f"{folder}/")]
            row = self._repository_diffs[max(folders, key=len)] if folders else None
        return row or {}


def add_reason(item: dict[str, Any], row: Mapping[str, Any], why: str | None = None) -> dict[str, Any]:
    """``row``'s `why` and `sent_by` on the held list's ``item``, which may say why itself. ``why``: this file's own, where
    the row's is about others."""
    known = {"why": item.get("why") or why or _get_kept(row).get("why"), "sent_by": row.get("kept_by")}
    item.update({key: value for key, value in known.items() if value})
    return item


def _get_kept(row: Mapping[str, Any]) -> dict[str, Any]:
    kept = (row.get("meta") or {}).get("kept")
    return kept if isinstance(kept, dict) and isinstance(kept.get("why"), str) else {}
