"""Fields other parts of the run add to its launch block (`config_inputs`, `inputs_unresolved`, config-file
errors). Kept on the run, so every launch PATCH carries them: the snapshot's own PATCH replaces the block."""

from __future__ import annotations

import threading
from typing import Any

from probe.sdk.routes import WriteOp, path_for
from probe.sdk.run.metadata import make_metadata_patch

#: Guards creating a run's `LaunchFields` the first time two threads ask.
_CREATE_LOCK = threading.Lock()


class LaunchFields:
    """One run's added launch fields, the last block its snapshot built, and the lock both writers take
    around build-and-queue, so a later PATCH never carries an older view."""

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self._fields: dict[str, Any] = {}
        self._errors: list[str] = []
        self.last_block: dict[str, Any] | None = None

    def build_block(self, block: dict[str, Any]) -> dict[str, Any]:
        """``block`` with the added fields on top; their errors join the block's."""
        out = {**block, **self._fields}
        errors = [*(block.get("errors") or []), *(e for e in self._errors if e not in (block.get("errors") or []))]
        if errors:
            out["errors"] = errors
        return out

    def add(self, run: Any, fields: dict[str, Any] | None = None, errors: list[str] | None = None) -> None:
        """Keep ``fields`` and ``errors`` and PATCH the run's launch block with them. A handle that never read its
        row's metadata (a deferred `probe exec` child's, `Run._is_row_unread`) keeps them and sends nothing: the PATCH
        replaces metadata, so it would wipe its launcher's (review of #6926 F3). Never raises."""
        try:
            with self.lock:
                self._fields.update(fields or {})
                self._errors.extend(errors or [])
                if getattr(run, "_is_row_unread", False):
                    return
                metadata = (getattr(run, "_data", None) or {}).get("metadata") or {}
                base = self.last_block if self.last_block is not None else (metadata.get("launch") or {})
                block = self.build_block(dict(base))
                self.last_block = block
                row = run._client.write(
                    "PATCH", path_for(WriteOp.RUN_PATCH, run.id), make_metadata_patch(metadata, {"launch": block})
                )
                if isinstance(row, dict) and row:
                    run._data = row
        except Exception:  # noqa: BLE001 -- a launch note never costs the run
            pass


def get_launch_fields(run: Any) -> LaunchFields:
    """The run's `LaunchFields`, made on first use."""
    found = run.__dict__.get("_launch_fields")
    if found is None:
        with _CREATE_LOCK:
            found = run.__dict__.setdefault("_launch_fields", LaunchFields())
    return found
