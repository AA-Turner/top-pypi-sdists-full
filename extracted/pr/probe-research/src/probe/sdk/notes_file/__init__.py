"""A note as a local file: the three paths, the base copy and its commit, the local merge, and what a
delivered queued push records in its checkout (`checkout.record_delivery`). Details: DESIGN.md beside this file."""

from __future__ import annotations

from .checkout import (NOTES_ROOT, SUMMARIES_ROOT, apply_landed, find_stale_checkout, get_checkout_paths,
                       is_own_delivery, record_delivery, refresh_if_clean)
from .notes_file import (
    KEPT_META,
    Merged,
    Paths,
    Report,
    Unreadable,
    commit,
    make_failed_report,
    merge_into_file,
    one_trailing_newline,
    read_meta,
    read_text,
    stamp_matches,
)

__all__ = [
    "KEPT_META", "NOTES_ROOT", "SUMMARIES_ROOT", "Merged", "Paths", "Report", "Unreadable",
    "apply_landed", "commit", "find_stale_checkout", "get_checkout_paths", "is_own_delivery",
    "make_failed_report", "merge_into_file", "one_trailing_newline", "read_meta", "read_text", "record_delivery", "refresh_if_clean", "stamp_matches",
]
