"""The send-time gate for files a sample part names while they upload (`files_to_link`, EL N17; twin:
app/runs/samples/file_links): kept for a server that links them, else taken off and counted, never lost silently."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .....foundation.safe_warn import safe_warn as _diagnostics

#: The server feature that links them; an older server drops the field with a 2xx.
FILES_TO_LINK_FEATURE = "samples_files_to_link"
FILES_TO_LINK_FIELD = "files_to_link"
#: The extra counting a part's files that never reach it.
ATTACH_FAILED = "attach_failed"


def gate_files_to_link(body: dict, is_declared: Callable[[], bool]) -> dict:
    """``body`` as it is when no part names files to link or the server declares `samples_files_to_link`
    (``is_declared``, asked only then; a failed ask raises, so the batch waits). Else each part loses them, counted
    in its `extras.attach_failed`, with one warning per batch: their uploads still go, unlinked."""
    samples = body.get("samples")
    if not isinstance(samples, list) or not any(map(has_files_to_link, samples)) or is_declared():
        return body
    count = sum(len(part[FILES_TO_LINK_FIELD]) for part in samples if has_files_to_link(part))
    _diagnostics.warn(f"probe: this Probe server does not link sample files sent after their row (feature "
                      f"{FILES_TO_LINK_FEATURE}), so {count} file(s) still uploading were left off their samples "
                      "(counted in extras.attach_failed; the files still upload). Upgrade the server to keep them.")
    return {**body, "samples": [drop_files_to_link(part) if has_files_to_link(part) else part for part in samples]}


def has_files_to_link(part: Any) -> bool:
    return isinstance(part, Mapping) and bool(part.get(FILES_TO_LINK_FIELD))


def drop_files_to_link(part: Mapping[str, Any]) -> dict:
    """``part`` without its files to link, each counted in its `extras.attach_failed`."""
    kept = {name: value for name, value in part.items() if name != FILES_TO_LINK_FIELD}
    extras = dict(part.get("extras") or {})
    count = extras.get(ATTACH_FAILED)
    extras[ATTACH_FAILED] = (count if isinstance(count, int) and count > 0 else 0) + len(part[FILES_TO_LINK_FIELD])
    kept["extras"] = extras
    return kept
