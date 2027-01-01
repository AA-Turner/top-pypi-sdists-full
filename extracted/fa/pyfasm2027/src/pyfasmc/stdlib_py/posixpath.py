"""Pure-FASM compiled `posixpath` subset implementing POSIX `/` path operations."""

from __future__ import annotations


def isabs(path: str) -> bool:
    return path.startswith("/")


def join(a: str, b: str) -> str:
    if len(b) == 0:
        if len(a) == 0 or a.endswith("/"):
            return a
        return a + "/"
    if b.startswith("/"):
        return b
    if len(a) == 0 or a.endswith("/"):
        return a + b
    return a + "/" + b


def basename(path: str) -> str:
    n: int = len(path)
    i: int = n - 1
    while i >= 0:
        if path[i] == "/":
            return path[i + 1 :]
        i -= 1
    return path


def dirname(path: str) -> str:
    n: int = len(path)
    i: int = n - 1
    while i >= 0:
        if path[i] == "/":
            if i == 0:
                return "/"
            return path[:i]
        i -= 1
    return ""


def normpath(path: str) -> str:
    if len(path) == 0:
        return "."
    initial_slash: bool = path.startswith("/")
    parts: list[str] = []
    for comp in path.split("/"):
        if len(comp) == 0 or comp == ".":
            continue
        if comp == "..":
            if len(parts) > 0 and parts[len(parts) - 1] != "..":
                parts.pop()
            elif not initial_slash:
                parts.append("..")
        else:
            parts.append(comp)
    res: str = "/".join(parts)
    if initial_slash:
        res = "/" + res
    return res if len(res) > 0 else "."


def split(path: str) -> tuple[str, str]:
    n: int = len(path)
    i: int = n - 1
    while i >= 0:
        if path[i] == "/":
            head: str = "/" if i == 0 else path[:i]
            return (head, path[i + 1 :])
        i -= 1
    return ("", path)


def splitext(path: str) -> tuple[str, str]:
    base: str = basename(path)
    dot: int = -1
    i: int = len(base) - 1
    while i >= 0:
        if base[i] == ".":
            dot = i
            break
        i -= 1
    if dot <= 0:
        return (path, "")
    cut: int = len(path) - (len(base) - dot)
    return (path[:cut], path[cut:])
