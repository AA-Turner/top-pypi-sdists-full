"""Where a checked-out note lives on this machine, and what a delivered queued push of it records there."""

from __future__ import annotations

from probe.foundation.durable.durable import file_lock
from probe.foundation.version_policy.version_policy import state_dir

from .notes_file import Paths, Unreadable, commit, read_meta, read_text

#: The state-dir folder each kind of checked-out document lives under: an
#: entity's note, and a project's or experiment's summary (`probe summary`).
NOTES_ROOT = "notes"
SUMMARIES_ROOT = "summaries"


def get_checkout_paths(
    settings,
    kind: str,
    entity_id: str,
    sub_note_id: str | None = None,
    *,
    root: str = NOTES_ROOT,
    draft: str | None = None,
    ext: str = ".md",
) -> Paths:
    """Where one entity note's three files live.

    ENTITY-ADDRESSED on purpose: `push` then finds the file from `--run <slug>`
    alone, with no path to remember and nothing to mistype. The cost is that two
    sessions resolve the same path, which `claim` answers rather than the layout.

    NOT the working directory. A note keeps "customer and commercial facts, legal
    status, incident history" verbatim, and cwd is usually a git work tree on a
    shared host -- one `git add -A` from committing a customer's prose. 0600 in
    the state dir is the same answer `team_note_file` already gives.

    `root` names the folder under the state dir (`summaries` for `probe
    summary`), and `draft` the file's stem in place of `note`: a summary is one
    draft PER SESSION (`<session id>.md`), because two sessions on one machine
    could both check out a clean shared file and overwrite each other before
    either pushes -- `claim` refuses only a dirty one.

    `ext` is the document's extension (`.html` for a summary checked out as
    a full page); the base, version and lock beside it are named by the stem
    alone, so one stem holds one draft in one format at a time.
    """
    folder = state_dir() / root / kind / entity_id
    stem = sub_note_id or draft or "note"
    base_dir = folder if sub_note_id is None else folder / "sub"
    document = base_dir / f"{stem}{ext}"
    return Paths(
        document=document,
        base=base_dir / f"{stem}.base",
        meta=base_dir / f"{stem}.meta.json",
        lock=base_dir / f"{stem}.lock",
        owner=getattr(settings, "base_url", "") or "",
        stamp=base_dir / f"{stem}.owner",
    )


def record_delivery(where: Paths, *, text: str, sent_version: int, version: int, queued_version: int) -> bool:
    """A queued push of this checkout landed: `text` sent against `sent_version` is now the note at
    `version`. Advance the base to it while the checkout is still at `sent_version`, so the next push
    is not read as a conflict with itself; `queued_version` (the version the push was queued at) is
    kept for `is_own_delivery`. The document is never touched. Whether it advanced."""
    try:
        with file_lock(where.lock):
            meta = read_meta(where.meta)
            if (str(meta.get("owner") or "").rstrip("/") != where.owner.rstrip("/")
                    or meta.get("version") != sent_version or read_text(where.base) is None):
                return False
            commit(where, body=text, version=version, write_document=False,
                   extra={"op_key": None, "delivered_from": queued_version})
    except (OSError, Unreadable):
        return False
    return True


def is_own_delivery(where: Paths, *, queued_version: int, document: str, version: int) -> bool:
    """Whether the note moved past `queued_version` only by this checkout's own queued pushes: its
    base is the note as it is now (`document` at `version`), advanced by `record_delivery` from a push
    queued at that same version. A later push queued there may then go out on top of them."""
    meta = read_meta(where.meta)
    try:
        base = read_text(where.base)
    except Unreadable:
        return False
    return (str(meta.get("owner") or "").rstrip("/") == where.owner.rstrip("/")
            and meta.get("delivered_from") == queued_version and meta.get("version") == version
            and base == document)
