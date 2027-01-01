"""Pure-FASM compiled `os.path` stdlib module."""

from __future__ import annotations

from _pyfasmc_native import (
    os_abspath,
    os_exists,
    os_filemtime,
    os_filesize,
    os_getenv,
    os_isdir,
    os_isfile,
)

sep: str = "/"


def exists(p: str) -> bool:
    return os_exists(p)


def expanduser(p: str) -> str:
    if len(p) == 0 or p[0] != "~":
        return p
    if len(p) > 1 and not (p[1] == "/" or p[1] == "\\"):
        return p
    home: str = os_getenv("USERPROFILE", "")
    if len(home) == 0:
        home = os_getenv("HOME", "")
    if len(home) == 0:
        return p
    if len(p) == 1:
        return home
    return home + p[1:]


def isfile(p: str) -> bool:
    return os_isfile(p)


def isdir(p: str) -> bool:
    return os_isdir(p)


def getsize(p: str) -> int:
    """Return file size in bytes via native OS metadata query."""
    if "\x00" in p:
        raise ValueError("embedded null character")
    if not os_isfile(p):
        raise OSError("File not found: " + p)
    return os_filesize(p)


def _is_sep(ch: str) -> bool:
    return ch == "/" or ch == "\\"


def join(a: str, b: str) -> str:
    if len(b) == 0:
        return a
    if _is_sep(b[0]) or (len(b) >= 2 and b[1] == ":"):
        return b
    if len(a) == 0:
        return b
    last: str = a[len(a) - 1]
    if _is_sep(last):
        return a + b
    return a + sep + b


def basename(p: str) -> str:
    i: int = len(p) - 1
    while i >= 0:
        if _is_sep(p[i]):
            return p[i + 1 :]
        i -= 1
    return p


def dirname(p: str) -> str:
    i: int = len(p) - 1
    while i >= 0:
        if _is_sep(p[i]):
            if i == 0:
                return p[0:1]
            return p[0:i]
        i -= 1
    return ""


def _norm_posix(p: str) -> str:
    parts: list[str] = p.split("/")
    stack: list[str] = []
    for seg in parts:
        if len(seg) == 0 or seg == ".":
            continue
        if seg == "..":
            if len(stack) > 0:
                stack.pop()
        else:
            stack.append(seg)
    return "/" + "/".join(stack)


def abspath(p: str) -> str:
    raw: str = os_abspath(p)
    if len(raw) > 0 and raw[0] == "/":
        return _norm_posix(raw)
    return raw


def realpath(p: str) -> str:
    """Return canonicalized path (delegates to `abspath`)."""
    return abspath(p)


def islink(p: str) -> bool:
    """Return whether `p` is a symbolic link (conservative False without native lstat)."""
    _p: str = p
    return False


def getmtime(p: str) -> float:
    """Return file modification time in Unix seconds via native OS metadata query."""
    if "\x00" in p:
        raise ValueError("embedded null character")
    if not os_exists(p):
        raise OSError("Path not found: " + p)
    return float(os_filemtime(p))


def relpath(p: str, start: str = ".") -> str:
    """Return a relative filepath to `p` from `start`."""
    ap: str = abspath(p).replace("\\", "/")
    st: str = abspath(start).replace("\\", "/")
    p_parts: list[str] = [seg for seg in ap.split("/") if len(seg) > 0]
    s_parts: list[str] = [seg for seg in st.split("/") if len(seg) > 0]
    i: int = 0
    limit: int = len(p_parts) if len(p_parts) < len(s_parts) else len(s_parts)
    while i < limit and p_parts[i] == s_parts[i]:
        i += 1
    out: list[str] = []
    j: int = i
    while j < len(s_parts):
        out.append("..")
        j += 1
    k: int = i
    while k < len(p_parts):
        out.append(p_parts[k])
        k += 1
    if len(out) == 0:
        return "."
    return "/".join(out)


def commonpath(paths: list[str]) -> str:
    """Return the longest common sub-path of each pathname in `paths`."""
    if len(paths) == 0:
        raise ValueError("commonpath() arg is an empty sequence")
    split_paths: list[list[str]] = []
    first_abs: bool = False
    first_drive: str = ""
    idx: int = 0
    while idx < len(paths):
        raw: str = paths[idx].replace("\\", "/")
        drive: str = ""
        rest: str = raw
        if len(raw) >= 2 and raw[1] == ":":
            drive = raw[:2].upper()
            rest = raw[2:]
        is_abs: bool = len(rest) > 0 and rest[0] == "/"
        if idx == 0:
            first_abs = is_abs
            first_drive = drive
        else:
            if drive != first_drive:
                raise ValueError("Paths don't have the same drive")
            if is_abs != first_abs:
                raise ValueError("Can't mix absolute and relative paths")
        segs: list[str] = [s for s in rest.split("/") if len(s) > 0 and s != "."]
        split_paths.append(segs)
        idx += 1
    prefix: list[str] = list(split_paths[0])
    pi: int = 1
    while pi < len(split_paths):
        cur: list[str] = split_paths[pi]
        lim: int = len(prefix) if len(prefix) < len(cur) else len(cur)
        k: int = 0
        while k < lim:
            a_seg: str = prefix[k].lower() if len(first_drive) > 0 else prefix[k]
            b_seg: str = cur[k].lower() if len(first_drive) > 0 else cur[k]
            if a_seg != b_seg:
                break
            k += 1
        prefix = prefix[:k]
        pi += 1
    joined: str = "/".join(prefix)
    if first_abs:
        return first_drive + "/" + joined
    return first_drive + joined


def splitext(p: str) -> tuple[str, str]:
    i: int = len(p) - 1
    while i >= 0:
        ch: str = p[i]
        if _is_sep(ch):
            return p, ""
        if ch == ".":
            if i == 0 or _is_sep(p[i - 1]):
                return p, ""
            return p[0:i], p[i:]
        i -= 1
    return p, ""
