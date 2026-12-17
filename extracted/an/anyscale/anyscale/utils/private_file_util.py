"""Write files that hold secrets, such as CLI tokens, so that only the owner can read them."""

import contextlib
import os
import pathlib
import tempfile


# Only the owner can open a folder or a file with these modes.
_PRIVATE_DIR_MODE = 0o700
_PRIVATE_FILE_MODE = 0o600


def _make_private_dirs(directory: str) -> None:
    """Create `directory` and each missing parent folder with mode 0700."""
    path = pathlib.Path(directory)
    # The list of parents is finite, also for a Windows drive that does not exist.
    missing = [folder for folder in (path, *path.parents) if not folder.is_dir()]
    for folder in reversed(missing):
        folder.mkdir(mode=_PRIVATE_DIR_MODE, exist_ok=True)
        # mkdir applies the umask to its mode, so set the mode here.
        folder.chmod(_PRIVATE_DIR_MODE)


def write_private_file(path: str, text: str) -> None:
    """Replace the file at `path` with `text`. Only the owner can read the new file.

    The text goes into a temp file in the same folder, and one rename puts that file in
    place. A reader sees the old file or the new file, never a part of one. When `path` is
    a symlink, the target of the link gets the text and the link stays. Each folder that
    this call creates gets mode 0700.
    """
    path = os.path.realpath(path)
    directory = os.path.dirname(path)
    _make_private_dirs(directory)
    fd, temp_path = tempfile.mkstemp(dir=directory, prefix=".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            # mkstemp asks for mode 0600, but the umask can remove bits from it.
            os.chmod(temp_path, _PRIVATE_FILE_MODE)
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_path, path)
    except BaseException:
        # BaseException also covers Ctrl-C. Remove the temp file, and keep the old file.
        with contextlib.suppress(FileNotFoundError):
            os.remove(temp_path)
        raise
