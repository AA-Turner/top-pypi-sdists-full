"""Where a model is staged while the SDK checks it: a fresh temporary folder."""

import os
import shutil
import tempfile
from collections.abc import Generator
from contextlib import contextmanager

#: Every staging folder's name starts with this.
STAGING_PREFIX = "tracebloc_staging_"


def new_staging_dir() -> str:
    """A new, empty staging folder in the system's temporary directory.

    Never beside the model: that folder is the user's, and a fixed name there
    met files of the user's or of an earlier upload. The caller removes it with
    :func:`remove_staging_dir`.
    """
    return tempfile.mkdtemp(prefix=STAGING_PREFIX)


def remove_staging_dir(path: str) -> None:
    """Delete a folder :func:`new_staging_dir` made, if it is still there.

    Any other path is left alone: a cleanup never deletes a folder the SDK
    did not make.
    """
    if os.path.basename(os.path.normpath(path)).startswith(STAGING_PREFIX):
        shutil.rmtree(path, ignore_errors=True)


@contextmanager
def staging_dir() -> Generator[str, None, None]:
    """A staging folder for one check, removed when the check ends."""
    path = new_staging_dir()
    try:
        yield path
    finally:
        remove_staging_dir(path)
