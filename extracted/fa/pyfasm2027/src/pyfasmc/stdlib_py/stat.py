"""Pure-FASM compiled `stat` subset for POSIX file mode constants and formatting."""

from __future__ import annotations

S_IFMT: int = 0o170000
S_IFIFO: int = 0o010000
S_IFCHR: int = 0o020000
S_IFDIR: int = 0o040000
S_IFBLK: int = 0o060000
S_IFREG: int = 0o100000
S_IFLNK: int = 0o120000
S_IFSOCK: int = 0o140000

S_ISUID: int = 0o4000
S_ISGID: int = 0o2000
S_ISVTX: int = 0o1000

S_IRUSR: int = 0o400
S_IWUSR: int = 0o200
S_IXUSR: int = 0o100
S_IRGRP: int = 0o040
S_IWGRP: int = 0o020
S_IXGRP: int = 0o010
S_IROTH: int = 0o004
S_IWOTH: int = 0o002
S_IXOTH: int = 0o001


def S_IMODE(mode: int) -> int:
    return mode & 0o7777


def S_IFMT_OF(mode: int) -> int:
    return mode & S_IFMT


def S_ISDIR(mode: int) -> bool:
    return (mode & S_IFMT) == S_IFDIR


def S_ISREG(mode: int) -> bool:
    return (mode & S_IFMT) == S_IFREG


def S_ISLNK(mode: int) -> bool:
    return (mode & S_IFMT) == S_IFLNK


def S_ISCHR(mode: int) -> bool:
    return (mode & S_IFMT) == S_IFCHR


def S_ISBLK(mode: int) -> bool:
    return (mode & S_IFMT) == S_IFBLK


def S_ISFIFO(mode: int) -> bool:
    return (mode & S_IFMT) == S_IFIFO


def S_ISSOCK(mode: int) -> bool:
    return (mode & S_IFMT) == S_IFSOCK


def filemode(mode: int) -> str:
    ft: int = mode & S_IFMT
    lead: str = "?"
    if ft == S_IFREG:
        lead = "-"
    elif ft == S_IFDIR:
        lead = "d"
    elif ft == S_IFLNK:
        lead = "l"
    elif ft == S_IFCHR:
        lead = "c"
    elif ft == S_IFBLK:
        lead = "b"
    elif ft == S_IFIFO:
        lead = "p"
    elif ft == S_IFSOCK:
        lead = "s"
    chars: list[str] = [lead]
    chars.append("r" if (mode & S_IRUSR) != 0 else "-")
    chars.append("w" if (mode & S_IWUSR) != 0 else "-")
    if (mode & S_ISUID) != 0:
        chars.append("s" if (mode & S_IXUSR) != 0 else "S")
    else:
        chars.append("x" if (mode & S_IXUSR) != 0 else "-")
    chars.append("r" if (mode & S_IRGRP) != 0 else "-")
    chars.append("w" if (mode & S_IWGRP) != 0 else "-")
    if (mode & S_ISGID) != 0:
        chars.append("s" if (mode & S_IXGRP) != 0 else "S")
    else:
        chars.append("x" if (mode & S_IXGRP) != 0 else "-")
    chars.append("r" if (mode & S_IROTH) != 0 else "-")
    chars.append("w" if (mode & S_IWOTH) != 0 else "-")
    if (mode & S_ISVTX) != 0:
        chars.append("t" if (mode & S_IXOTH) != 0 else "T")
    else:
        chars.append("x" if (mode & S_IXOTH) != 0 else "-")
    return "".join(chars)
