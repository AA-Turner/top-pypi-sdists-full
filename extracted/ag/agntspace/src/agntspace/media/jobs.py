"""In-process live-phase registry for media transcription jobs.

The DURABLE record is the WorkQueue row (status, attempts, result — survives
restart, drives retry). This registry adds only what the queue can't see:
which phase a running job is in and how far along it is, fed by yt-dlp
progress hooks and the service's phase transitions. A restart loses phase
granularity, never the job — the inverse durability trade of
``video/jobs.py``, correct here because the job itself is queue-backed.

Thread-safe with a plain ``threading.Lock``: yt-dlp progress hooks fire on
the download worker thread while readers run on the event loop.
"""

from __future__ import annotations

import threading
import time

_PHASES = ("queued", "probing", "captions", "downloading", "transcribing", "polishing", "filing")  # arch:deterministic — the engine's own pipeline stage order (drives the progress ratio), internal bookkeeping keys like correlation prefixes


class MediaPhaseRegistry:
    """Live phase/progress keyed by the job's URL (exactly as enqueued).

    Keyed by URL rather than work-queue row id because handlers receive only
    their payload — and the jobs route can join registry rows against each
    queue row's ``payload.url`` without any queue-side changes. The queue's
    payload dedup guarantees at most one live job per URL string.
    """

    def __init__(self, max_entries: int = 200):
        self._lock = threading.Lock()
        self._jobs: dict[str, dict] = {}
        self._max = max_entries

    def update(self, key: str, **fields) -> None:
        """Merge ``phase`` / ``progress`` / ``title`` / ``detail`` for a job."""
        with self._lock:
            row = self._jobs.setdefault(str(key), {"key": str(key)})
            row.update({k: v for k, v in fields.items() if v is not None})
            row["updated_at"] = time.time()
            if len(self._jobs) > self._max:
                oldest = min(self._jobs, key=lambda k: self._jobs[k].get("updated_at", 0))
                self._jobs.pop(oldest, None)

    def get(self, key: str) -> dict | None:
        with self._lock:
            row = self._jobs.get(str(key))
            return dict(row) if row else None

    def clear(self, key: str) -> None:
        with self._lock:
            self._jobs.pop(str(key), None)

    @staticmethod
    def progress_ratio(phase: str, phase_progress: float = 0.0) -> float:
        """Coarse overall ratio from (phase, within-phase progress) — for the
        UI bar only, never presented as a precise number."""
        try:
            idx = _PHASES.index(phase)
        except ValueError:
            return 0.0
        span = 1.0 / max(1, len(_PHASES) - 1)
        return min(1.0, idx * span + max(0.0, min(1.0, phase_progress)) * span)


_registry: MediaPhaseRegistry | None = None
_registry_lock = threading.Lock()


def get_media_registry() -> MediaPhaseRegistry:
    global _registry
    with _registry_lock:
        if _registry is None:
            _registry = MediaPhaseRegistry()
        return _registry
