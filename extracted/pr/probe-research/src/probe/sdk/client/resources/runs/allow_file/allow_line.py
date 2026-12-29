"""The line `probe run allow-file` writes so later runs send the file too (twin: app/files/artifacts): in `.probeallow` for
a file committed at HEAD with these bytes, so the hash it publishes is one the repo already does (E10); in the clone's
private list for any other."""

from __future__ import annotations

import os
from datetime import date

from ..... import errors

#: Why no line was written, by case.
RUN_ONLY_ASKED = "you passed --this-run-only"
RUN_ONLY_FENCED = "a sandboxed agent's `probe` runs no git, so it cannot tell the file is committed"
RUN_ONLY_NOT_WRITTEN = "the `.probeallow` line could not be written"
RUN_ONLY_KEY_LIKE_PATH = "its path looks like it holds a key, and a `.probeallow` line would write that path down"
RUN_ONLY_NO_GIT = "this folder is in no git repository to keep a line for later runs in"
RUN_ONLY_IN_REMOVED = "the version it changes may hold a key too, so later runs hold it again until it is committed and allowed"


def save_allow_line(
    root: str, rel: str, sha256: str, record: dict, *, is_this_run_only: bool
) -> tuple[str | None, str | None]:
    """``(the file written, None)``, else ``(None, why not)``. ``record``: what held the file."""
    from probe.foundation.service_api.env import CALLER_FENCED_ENV

    from .....capture import code as _snapshot
    from .....held_files import mask_path

    if is_this_run_only:
        return None, RUN_ONLY_ASKED
    if os.environ.get(CALLER_FENCED_ENV) == "1":
        return None, RUN_ONLY_FENCED
    if mask_path(rel) != rel:
        return None, RUN_ONLY_KEY_LIKE_PATH
    try:
        allow = _snapshot.AllowList.load(root)
        if _snapshot.is_same_as_head(root, rel, sha256):
            allow.save_line(rel, sha256, _make_note(record))
            return allow.path, None
        if allow.private_path is None:
            return None, RUN_ONLY_NO_GIT
        if record.get("in_removed"):
            return None, RUN_ONLY_IN_REMOVED
        allow.save_private_line(rel, sha256, _make_note(record))
    except (OSError, errors.RosError) as exc:
        # The upload is done and confirmed: a line that could not be written never turns it into a failure.
        return None, f"{RUN_ONLY_NOT_WRITTEN}: {exc}"
    return allow.private_path, None


def _make_note(record: dict) -> str:
    """The line's comment: what held the file, and when it was let through."""
    rules = "+".join(str(r) for r in record.get("rules") or ()) or str(record.get("found_in") or "name")
    lines = [str(n) for n in record.get("lines") or ()][:5]
    where = f", line{'s' if len(lines) > 1 else ''} {', '.join(lines)}" if lines else ""
    return f"{rules}{where}, {date.today().isoformat()} (probe run allow-file)"
