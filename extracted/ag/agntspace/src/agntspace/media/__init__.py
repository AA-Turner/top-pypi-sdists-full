"""Media transcription subsystem — video/audio URL → clean transcript → KB.

The user names a single video URL (YouTube, TikTok, Twitter/X, Instagram,
Facebook — anything yt-dlp extracts); the pipeline probes it, prefers
human-authored captions, otherwise downloads the best single audio format and
runs the existing transcription chain (``llm/transcribe.py``), formats a
timestamped transcript, optionally polishes it with the LLM, and files it
into ``knowledge/{kb}/inbox/`` where the standard ingest pipeline takes over.

Architecture:
  fetcher.py    — yt-dlp wrapper (probe / captions / audio) + URL safety gate
  captions.py   — VTT/SRT → timed segments
  formatter.py  — segments → frontmatter + markdown body (pure)
  polish.py     — optional LLM cleanup pass (best-effort, guarded)
  service.py    — MediaTranscribeService orchestrator
  jobs.py       — in-process live-phase registry (durable truth = WorkQueue)

yt-dlp is an optional dependency: the package imports cleanly without
``pip install 'agntspace[media]'``; acquisition raises a clear, actionable
error carrying :data:`MEDIA_DEPS_MISSING_MSG` when it is absent.
"""

from __future__ import annotations

__all__ = [
    "MEDIA_DEPS_MISSING_MSG",
    "MediaFetchError",
    "MediaProbe",
    "MediaTranscribeService",
    "get_media_registry",
    "media_available",
]

# Public API re-exports — implementations live in submodules. None of these
# imports pull in yt-dlp (it is lazy inside fetcher's functions).
from .fetcher import MEDIA_DEPS_MISSING_MSG, MediaFetchError, MediaProbe  # noqa: E402
from .fetcher import yt_dlp_available as media_available  # noqa: E402
from .jobs import get_media_registry  # noqa: E402
from .service import MediaTranscribeService  # noqa: E402
