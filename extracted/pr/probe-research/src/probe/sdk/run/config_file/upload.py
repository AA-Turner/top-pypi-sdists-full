"""Keep a run's config file on the run: its scrubbed text, uploaded once per run as the system file kind
`config_file`. The owner writer only; a failure is a launch error, never a raise."""

from __future__ import annotations

import os
import tempfile
from typing import Any

from ...artifact.kinds import ArtifactKind
from .config_file import ConfigFile, keep_config_text
from .formats import CONTENT_TYPES

#: Where the kept copy is filed on the run.
ARTIFACT_PREFIX = "probe/config/"


def upload_config_file(run: Any, found: ConfigFile) -> str | None:
    """Upload ``found``'s scrubbed text unless the run already holds a config file. The launch error to
    record, or None. Never raises."""
    try:
        if _has_config_file(run):
            return None
        text = keep_config_text(found, run=run.id)
        folder = _get_staging_folder()
        handle, staged = tempfile.mkstemp(prefix="config-", suffix=os.path.splitext(found.path)[1], dir=folder)
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as out:
                out.write(text)
            from probe.sdk.guard import raise_to_caller

            with raise_to_caller("the config file"):  # a failure is said in the launch's errors (`return` below)
                run.log_artifact(
                    ARTIFACT_PREFIX + found.name,
                    path=staged,
                    kind=ArtifactKind.CONFIG_FILE.value,
                    content_type=CONTENT_TYPES.get(found.form) if found.form else None,
                    meta={
                        "source_path": os.path.abspath(found.path),
                        "source_sha256": found.sha256,
                        "format": found.form.value if found.form else None,
                        "redacted": text != found.text,
                        # Read at start, never written by the run: not one of its outputs (lineage).
                        "written_during_run": False,
                    },
                )
        finally:
            try:
                os.unlink(staged)
            except OSError:
                pass
    except Exception as exc:  # noqa: BLE001 -- never into the job
        return f"config_file {found.name}: not kept on the run ({type(exc).__name__}: {exc})"
    return None


def _has_config_file(run: Any) -> bool:
    """Whether the run already holds one (its launcher kept it, or a restart did): kept once per run.
    A read that fails says no."""
    try:
        rows = run._client.list_run_artifacts(run.id, kind=ArtifactKind.CONFIG_FILE.value)
    except Exception:  # noqa: BLE001
        return False
    return any(isinstance(row, dict) and row.get("kind") == ArtifactKind.CONFIG_FILE.value for row in rows or [])


def _get_staging_folder() -> str:
    """Probe's own state folder: a file there is never recorded as the run's read or write."""
    from ....foundation.durable.homedir import state_base

    folder = state_base() / "probe" / "config-files"
    folder.mkdir(parents=True, exist_ok=True)
    return str(folder)
