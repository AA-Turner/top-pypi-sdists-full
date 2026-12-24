"""A local path on its way to Probe: left out when it looks like it holds a key, unless its write keeps its text."""

from __future__ import annotations

import os

from .keep_secrets import get_keep_reason
from .notices import note_hidden

#: What a row says in place of a local path left out. Never empty: a pointer row needs a uri or a `meta.local_path`.
WITHHELD_PATH = "<withheld: the path looks like it holds a credential>"


def should_withhold_path(path: str | os.PathLike, *, run: object = None) -> bool:
    """True: send `WITHHELD_PATH`, not ``path`` (the person is told so here)."""
    from .. import secret_gate

    if get_keep_reason(run) is not None or not secret_gate.has_credential_in_path(path):
        return False
    note_hidden("the file's local path", run=run)
    return True
