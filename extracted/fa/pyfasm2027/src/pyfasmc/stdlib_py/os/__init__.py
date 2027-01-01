"""Pure-FASM compiled `os` stdlib package."""

from __future__ import annotations

from _pyfasmc_native import (
    os_filemtime,
    os_filesize,
    os_getcwd,
    os_getenv,
    os_isdir,
    os_listdir,
    os_mkdir,
    os_name,
    os_remove,
    os_replace,
    os_rmdir,
)

from . import path as path

name: str = os_name()
sep: str = "\\" if name == "nt" else "/"
pathsep: str = ";" if name == "nt" else ":"
SEEK_SET: int = 0
SEEK_CUR: int = 1
SEEK_END: int = 2


class _Environ:
    """Minimal read-only environment mapping backed by OS API."""

    def get(self, key: str, default: str = "") -> str:
        return os_getenv(key, default)

    def __getitem__(self, key: str) -> str:
        sentinel: str = "\x01__PYFASMC_ENV_MISSING__\x01"
        val: str = os_getenv(key, sentinel)
        if val == sentinel:
            raise KeyError("Environment variable not found: " + key)
        return val

    def __contains__(self, key: str) -> bool:
        sentinel: str = "\x01__PYFASMC_ENV_MISSING__\x01"
        return os_getenv(key, sentinel) != sentinel


environ: _Environ = _Environ()


def getenv(key: str, default: str = "") -> str:
    return os_getenv(key, default)


def remove(p: str) -> None:
    os_remove(p)


def replace(src: str, dst: str) -> None:
    os_replace(src, dst)


def rename(src: str, dst: str) -> None:
    os_replace(src, dst)


def getcwd() -> str:
    return os_getcwd()


def mkdir(p: str) -> None:
    if os_isdir(p):
        raise OSError("Directory already exists: " + p)
    ok: bool = os_mkdir(p)
    if not ok and not os_isdir(p):
        raise OSError("Failed to create directory: " + p)


def makedirs(p: str, exist_ok: bool = False) -> None:
    norm: str = p.replace("\\", "/")
    if len(norm) == 0:
        raise ValueError("Empty directory path")
    if os_isdir(norm):
        if exist_ok:
            return
        raise OSError("Directory already exists: " + p)
    parts: list[str] = norm.split("/")
    cur: str = ""
    i: int = 0
    while i < len(parts):
        seg: str = parts[i]
        if i == 0 and len(seg) == 0:
            cur = "/"
            i += 1
            continue
        if len(seg) == 0 or seg == ".":
            i += 1
            continue
        if i == 0 and len(seg) == 2 and seg[1] == ":":
            cur = seg
            i += 1
            continue
        if len(cur) == 0:
            cur = seg
        elif cur == "/":
            cur = "/" + seg
        else:
            cur = cur + "/" + seg
        if not os_isdir(cur):
            ok: bool = os_mkdir(cur)
            if not ok and not os_isdir(cur):
                raise OSError("Failed to create directory: " + cur)
        i += 1


def listdir(p: str = ".") -> list[str]:
    """Return directory entries (excluding `.` and `..`) via native OS API."""
    raw: str = os_listdir(p)
    if len(raw) == 0:
        return []
    return raw.split("\n")


def rmdir(p: str) -> None:
    """Remove an empty directory via native OS API."""
    ok: bool = os_rmdir(p)
    if not ok:
        raise OSError("Failed to remove directory: " + p)


def geteuid() -> int:
    """Return conservative non-root effective UID fallback (1000) without native geteuid."""
    return 1000


class _StatResult:
    """Minimal stat result returned by `DirEntry.stat()`."""

    st_size: int
    st_mtime: float
    st_mode: int

    def __init__(self, st_size: int, st_mtime: float, st_mode: int) -> None:
        self.st_size = st_size
        self.st_mtime = st_mtime
        self.st_mode = st_mode


class DirEntry:
    """Directory entry returned by `os.scandir`."""

    name: str
    path: str

    def __init__(self, name: str, full_path: str) -> None:
        self.name = name
        self.path = full_path

    def is_dir(self, follow_symlinks: bool = True) -> bool:
        _fs: bool = follow_symlinks
        return os_isdir(self.path)

    def is_file(self, follow_symlinks: bool = True) -> bool:
        _fs: bool = follow_symlinks
        return path.isfile(self.path)

    def stat(self, follow_symlinks: bool = True) -> _StatResult:
        _fs: bool = follow_symlinks
        is_d: bool = os_isdir(self.path)
        sz: int = 0 if is_d else os_filesize(self.path)
        mt: float = float(os_filemtime(self.path))
        mode: int = 0o040755 if is_d else 0o100644
        return _StatResult(sz, mt, mode)


def scandir(p: str = ".") -> list[DirEntry]:
    """Return directory entries with metadata methods via native `os_listdir`."""
    entries: list[str] = listdir(p)
    out: list[DirEntry] = []
    for nm in entries:
        out.append(DirEntry(nm, path.join(p, nm)))
    return out


def walk(top: str) -> list[tuple[str, list[str], list[str]]]:
    """Top-down directory walk returning `(dirpath, dirnames, filenames)` tuples."""
    out: list[tuple[str, list[str], list[str]]] = []
    stack: list[str] = [top]
    while len(stack) > 0:
        cur: str = stack.pop()
        if not os_isdir(cur):
            continue
        entries: list[str] = listdir(cur)
        dirs: list[str] = []
        files: list[str] = []
        for nm in entries:
            full: str = path.join(cur, nm)
            if os_isdir(full):
                dirs.append(nm)
            else:
                files.append(nm)
        out.append((cur, dirs, files))
        idx: int = len(dirs) - 1
        while idx >= 0:
            stack.append(path.join(cur, dirs[idx]))
            idx -= 1
    return out
