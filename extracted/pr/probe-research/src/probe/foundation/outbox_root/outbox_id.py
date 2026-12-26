"""Which outbox it is: a random id in its root. A path does not say it, as `$TMPDIR/probe-outbox-<uid>` is one path on
every machine, on each one's own disk, and stays the same when the folder is deleted and made anew (DESIGN.md)."""

from __future__ import annotations

import contextlib
import os
import re
import uuid
from pathlib import Path

OUTBOX_ID_FILE = ".outbox-id"
_ID = re.compile(r"[0-9a-f]{32}")


def load_outbox_id(root: str | os.PathLike) -> str | None:
    """None: no outbox is there, or none that says who it is."""
    try:
        text = (Path(root) / OUTBOX_ID_FILE).read_text().strip()
    except (OSError, ValueError):
        return None
    return text if _ID.fullmatch(text) else None


def ensure_outbox_id(root: str | os.PathLike) -> str | None:
    """The id of the outbox at ``root``, made once: of two processes at it, both get the first one's. None where it cannot
    be kept, or there is no such folder."""
    known = load_outbox_id(root)
    if known is not None:
        return known
    path = Path(root) / OUTBOX_ID_FILE
    staged = path.with_name(f"{path.name}.{uuid.uuid4().hex}")
    try:
        is_damaged = path.exists() and load_outbox_id(root) is None  # a power cut emptied it, not one just made
        fd = os.open(staged, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as handle:
            handle.write(uuid.uuid4().hex + "\n")
        try:
            if is_damaged:
                raise OSError
            os.link(staged, path)
        except FileExistsError:
            pass
        except OSError:  # or a disk with no hard links: of two at once the last wins, and the first one's no longer matches
            os.replace(staged, path)
    except OSError:
        return None
    finally:
        with contextlib.suppress(OSError):
            staged.unlink(missing_ok=True)
    return load_outbox_id(root)
