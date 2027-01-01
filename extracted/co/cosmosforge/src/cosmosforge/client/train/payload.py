"""Bounded plain-file inventories shared by local snapshotting and tests."""
import os
import stat
from pathlib import Path

MAX_BYTES = 100 * 1024**3
MAX_FILES = 100000


def inventory(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError('Expected a regular task directory.')
    result = []
    total = 0
    for parent, dirs, files in os.walk(root, followlinks=False):
        for filename in sorted(dirs + files):
            path = Path(parent) / filename
            info = path.lstat()
            if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
                raise ValueError('Only regular files and directories are supported; links are rejected.')
            relative = path.relative_to(root).as_posix()
            if '\\' in relative or any(ord(c) < 32 for c in relative):
                raise ValueError('Control characters and backslashes in filenames are unsupported.')
            size = info.st_size if stat.S_ISREG(info.st_mode) else 0
            total += size
            if len(result) >= MAX_FILES or total > MAX_BYTES:
                raise ValueError('Upload exceeds 100 GiB or 100,000 entries.')
            result.append({'path': relative, 'directory': stat.S_ISDIR(info.st_mode),
                           'bytes': size, 'executable': bool(info.st_mode & 0o111) if stat.S_ISREG(info.st_mode) else False})
    return sorted(result, key=lambda row: row['path'])
