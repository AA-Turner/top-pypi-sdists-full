"""The mark a drain leaves in a queue when the server slows the team's metric writes (429 `team_write_slowed`,
team-metric-guard O5), which the training process's poller reads to say so (`notices._say_team_slowed`).

Its own file, not status.json: a later pass's success rewrites status.json's `last_error`, and an older release
rewrites status.json from the keys it knows, so a slow-down that came while `finish()` waited was never said.
Written when the 429 is settled, not at the end of the pass, so a wait that ends first still reads it.
"""

from __future__ import annotations

from pathlib import Path

from ....foundation.durable.durable import SYNC_NONE, now_iso, write_text_atomic

#: The queue file holding when its last write was slowed (an ISO stamp; rewritten by each slow-down, never cleared).
SLOWED_MARK_FILE = "team_slowed_at"


def save_slowed_mark(journal_dir: Path) -> None:
    """Stamp ``journal_dir`` as slowed now. Never raises: a mark may never break the drain."""
    try:
        write_text_atomic(Path(journal_dir) / SLOWED_MARK_FILE, now_iso() + "\n", mode=0o600, sync=SYNC_NONE)
    except Exception:  # noqa: BLE001 -- see the docstring
        pass


def save_client_slowed_mark(client: object) -> None:
    """A write the training process sent itself and the server slowed: its client's queue is marked as a drain's
    would be. Never raises."""
    try:
        journal = getattr(client, "journal", None)
        if journal is not None:
            journal._ensure()  # a first write's queue folder is made when it is queued, after this
            save_slowed_mark(journal.dir)
    except Exception:  # noqa: BLE001 -- a mark may never break a write
        pass


def load_slowed_mark(journal_dir: Path) -> str | None:
    """The queue's last slow-down stamp, or None (never slowed, or unreadable)."""
    try:
        return (Path(journal_dir) / SLOWED_MARK_FILE).read_text().strip() or None
    except (OSError, ValueError):
        return None
