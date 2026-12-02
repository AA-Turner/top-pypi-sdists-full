"""GEPA checkpoint-resume continuity: a ``run_id`` sidecar in the ``log_dir``.

GEPA's identity for a resumed job is its ``log_dir`` (== gepa's
``run_dir``): it reloads ``gepa_state.bin`` and continues iteration/budget. But
the SDK mints a fresh ``run_id`` per ``compile()``, so N resumes become N
unrelated optimization-run rows. This module persists the server-assigned
``run_id`` as ``cmpnd_run.json`` alongside GEPA's own state, and reads it back on
resume so the SDK re-adopts the original id (one continuous run).

Resume is detected by GEPA's ``gepa_state.bin`` checkpoint: if it is present the
next ``compile()`` continues cumulative state, so the SDK must re-adopt; if it is
absent (a fresh ``log_dir``, or a first run that died before its first
checkpoint) GEPA starts over and the SDK mints a new run.
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime

logger = logging.getLogger(__name__)

_SIDECAR = "cmpnd_run.json"
_CHECKPOINT = "gepa_state.bin"


def sidecar_path(log_dir: str) -> str:
    return os.path.join(log_dir, _SIDECAR)


def write_run_id(
    log_dir: str,
    run_id: str,
    program_id: str | None,
    start_time: datetime | None,
    *,
    record_rows: int | None = None,
) -> None:
    """Persist the server-assigned ``run_id`` into ``log_dir`` so a later resume
    can re-adopt it. Called at ``start()``, which runs before GEPA creates its
    ``run_dir`` — so create the directory if it isn't there yet. Best-effort: a
    write failure must not break the optimization run.

    ``record_rows`` is how many rows of the run's streamed record GEPA's saved state
    covers, rewritten each time GEPA saves its state. A resume rewinds the record to
    that count. None for a run whose rows go in whole records, which states no count.
    """
    payload: dict[str, object] = {
        "run_id": run_id,
        "program_id": program_id,
        "start_time": start_time.isoformat() if start_time is not None else None,
    }
    if record_rows is not None:
        payload["record_rows"] = int(record_rows)
    try:
        os.makedirs(log_dir, exist_ok=True)
        with open(sidecar_path(log_dir), "w", encoding="utf-8") as f:
            json.dump(payload, f)
    except OSError as e:
        logger.warning("could not write resume sidecar in %s: %s", log_dir, e)


def read_record_rows(log_dir: str) -> int | None:
    """How many streamed record rows the sidecar says GEPA's saved state covers.

    None when the sidecar states no count: it is unreadable, or a run whose rows went
    in whole records wrote it.
    """
    try:
        with open(sidecar_path(log_dir), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    rows = data.get("record_rows") if isinstance(data, dict) else None
    if isinstance(rows, bool) or not isinstance(rows, int) or rows < 0:
        return None
    return rows


def read_resumable(log_dir: str, program_id: str | None) -> tuple[str, datetime | None] | None:
    """Return ``(run_id, start_time)`` to re-adopt, or ``None`` if this is not a
    resumable job.

    Resumable requires: GEPA's ``gepa_state.bin`` checkpoint present (else GEPA
    itself starts fresh) AND a readable sidecar carrying a ``run_id``. A definite
    ``program_id`` mismatch (a different program reusing the same ``log_dir``) is
    rejected so it can't hijack the id. A missing program id on either side errs
    toward stitching, since ``log_dir`` is the strong identity signal. A sidecar an
    older SDK wrote names no program id, so it stitches.
    """
    if not os.path.exists(os.path.join(log_dir, _CHECKPOINT)):
        return None
    try:
        with open(sidecar_path(log_dir), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None

    run_id = data.get("run_id")
    if not run_id:
        return None

    prior_program = data.get("program_id")
    if prior_program is not None and program_id is not None and prior_program != program_id:
        logger.warning(
            "resume sidecar in %s is for a different program (%s != %s); not re-adopting",
            log_dir,
            prior_program,
            program_id,
        )
        return None

    start_time = None
    raw_start = data.get("start_time")
    if raw_start:
        try:
            start_time = datetime.fromisoformat(raw_start)
        except ValueError:
            start_time = None
    return str(run_id), start_time
