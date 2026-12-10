"""The retired mark: Probe refused this machine's login for good (alerting audit T6), so no service starts
for background work until a new sign-in. One file, `<service root>/retired.json`."""

from __future__ import annotations

import contextlib
import hashlib
import json
import time
from dataclasses import asdict, dataclass

from ..durable.durable import write_json_atomic
from ..service_api import paths


@dataclass(frozen=True)
class RetiredMark:
    """Which login was refused (its key's sha256, never the key), why, by which server, and when."""

    fingerprint: str
    reason: str
    base_url: str
    at: float


def get_fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def save_retired_mark(token: str, reason: str, base_url: str) -> None:
    """Write the mark for `token` (a uniquely named temp file, then a rename). Never raises: the next refusal
    writes it."""
    mark = RetiredMark(get_fingerprint(token), reason, base_url, time.time())
    path = paths.get_retired_mark_path()
    with contextlib.suppress(OSError):
        paths.private_dir(path.parent)
        write_json_atomic(path, asdict(mark), indent=None, mode=0o600)


def load_retired_mark() -> RetiredMark | None:
    """The mark, or None (none, or one that cannot be read: it is written whole, so that is not ours)."""
    try:
        data = json.loads(paths.get_retired_mark_path().read_text(encoding="utf-8"))
        return RetiredMark(str(data["fingerprint"]), str(data["reason"]), str(data["base_url"]), float(data["at"]))
    except (OSError, ValueError, TypeError, KeyError):
        return None


def clear_retired_mark(fingerprint: str | None = None) -> None:
    """Services start again (a new sign-in, or the key taken again). With `fingerprint`, only while the mark
    still names that key: a refusal another process just wrote for the current login stays. Never raises."""
    if fingerprint is not None:
        mark = load_retired_mark()
        if mark is None or mark.fingerprint != fingerprint:
            return
    with contextlib.suppress(OSError):
        paths.get_retired_mark_path().unlink()
