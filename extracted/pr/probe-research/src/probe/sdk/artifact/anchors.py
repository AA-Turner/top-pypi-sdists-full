"""What an artifact hangs off -- the closed anchor vocabulary.

Its own module so `multipart.py` can name an anchor without importing `client.py`
(which imports `run.py`, which imports it). `client.Anchor` re-exports this.
"""

from __future__ import annotations

from enum import Enum

from .. import errors


class Anchor(str, Enum):
    """What an artifact hangs off.

    The database CHECKs that exactly one anchor is set, so this is a closed
    vocabulary, not a hint. Four of these are *artifacts*; workspace and shared are
    *files*, which is a different noun on the wire (see :meth:`Client.upload_file`).
    """

    RUN = "run"
    EXPERIMENT = "experiment"
    PROJECT = "project"
    WORKSPACE = "workspace"
    SHARED = "shared"


#: Anchors addressed as "files": identity is (anchor, name), not (anchor, name,
#: content_hash), so re-uploading a name REPLACES it at confirm time. No
#: metadata-only form: a file is its bytes.
FILE_ANCHORS = frozenset({Anchor.WORKSPACE, Anchor.SHARED})

#: What a new workspace or non-dataset Shared file, version or move gets before anything is sent or queued: the
#: server's files freeze (C6, `FILES_FREEZE` in `app/capture/clients/messages`) refuses every one, so a queued one
#: only dead-letters (wave-3 smoke of #6853).
TEAM_FILES_READ_ONLY = (
    "Team-level files are read-only now: workspace files, and Shared files that are not team datasets, take no new "
    "file, version or move (list, download and delete still work), so nothing was sent or queued. Register data as "
    "a team dataset with `probe dataset add PATH --name NAME`, or file it under a run or project: `probe artifact "
    "add RUN FILE`, `probe artifact add FILE --project P`."
)


def refuse_team_file_write(anchor: Anchor | str) -> None:
    """Raise `errors.TeamFilesReadOnly` for a write into the workspace or Shared (`FILE_ANCHORS`). Team datasets
    host their bytes through the catalog's own door, never through here."""
    if Anchor(anchor) in FILE_ANCHORS:
        raise errors.TeamFilesReadOnly(TEAM_FILES_READ_ONLY)
