"""Where a ``.zip`` holds its ``.py`` files: a header is read from its top level only."""

from __future__ import annotations

import zipfile
from pathlib import Path

from tracebloc.validation.header_rules import NO_TOP_LEVEL_SOURCE


def top_level_sources(archive: zipfile.ZipFile) -> list[str]:
    """The ``.py`` members outside any folder, the only ones a header is read from."""
    return sorted(m for m in archive.namelist() if "/" not in m and m.endswith(".py"))


def no_task_message(path: Path | None) -> str:
    """The refusal for a model that declares no task and came without a dataset. A
    ``.zip`` with no top-level ``.py`` is told that: a header in a folder is not read."""
    if path is not None and path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            if not top_level_sources(archive):
                return f"{NO_TOP_LEVEL_SOURCE} Or pass dataset_id so the use case names the task."
    return (
        "The model declares no task, so tracebloc cannot tell which head to "
        "build. Pass dataset_id so the use case names it."
    )
