"""Pure-FASM compiled `pathlib` module (`Path` over compiled `os` and `os.path`)."""

from __future__ import annotations

import os
import os.path as osp


class _StatResult:
    """Minimal file metadata object returned by `Path.stat()`."""

    st_size: int
    st_mtime: float

    def __init__(self, st_size: int, st_mtime: float = 0.0) -> None:
        self.st_size = st_size
        self.st_mtime = st_mtime


class Path:
    """Lightweight filesystem path object supporting `/` joining and text/binary I/O."""

    raw: str

    def __init__(self, path: str) -> None:
        self.raw = path

    def __str__(self) -> str:
        return self.raw

    def __eq__(self, other: Path) -> bool:  # type: ignore[override]
        return self.raw == other.raw

    def __ne__(self, other: Path) -> bool:  # type: ignore[override]
        return self.raw != other.raw

    def __truediv__(self, child: str) -> Path:
        return Path(osp.join(self.raw, child))

    def joinpath(self, child: str) -> Path:
        return Path(osp.join(self.raw, child))

    def name(self) -> str:
        return osp.basename(self.raw)

    def parent(self) -> Path:
        p: str = osp.dirname(self.raw)
        if len(p) == 0:
            return Path(".")
        return Path(p)

    def suffix(self) -> str:
        _root, ext = osp.splitext(self.name())
        return ext

    def suffixes(self) -> list[str]:
        nm: str = self.name()
        if len(nm) == 0 or nm.endswith("."):
            return []
        start: int = 0
        while start < len(nm) and nm[start] == ".":
            start += 1
        trimmed: str = nm[start:]
        parts: list[str] = trimmed.split(".")
        if len(parts) <= 1:
            return []
        out: list[str] = []
        i: int = 1
        while i < len(parts):
            out.append("." + parts[i])
            i += 1
        return out

    def stem(self) -> str:
        root, _ext = osp.splitext(self.name())
        return root

    def with_name(self, name: str) -> Path:
        p: str = osp.dirname(self.raw)
        if len(p) == 0:
            return Path(name)
        return Path(osp.join(p, name))

    def is_absolute(self) -> bool:
        r: str = self.raw
        if len(r) == 0:
            return False
        if r[0] == "/" or r[0] == "\\":
            return True
        return len(r) >= 3 and r[1] == ":" and (r[2] == "/" or r[2] == "\\")

    def with_suffix(self, suffix: str) -> Path:
        root, _ext = osp.splitext(self.raw)
        return Path(root + suffix)

    def exists(self) -> bool:
        return osp.exists(self.raw)

    def resolve(self) -> Path:
        return Path(osp.abspath(self.raw))

    def as_uri(self) -> str:
        full: str = osp.abspath(self.raw).replace("\\", "/")
        if full.startswith("/"):
            return "file://" + full
        return "file:///" + full

    def is_file(self) -> bool:
        return osp.isfile(self.raw)

    def is_dir(self) -> bool:
        return osp.isdir(self.raw)

    def iterdir(self) -> list[Path]:
        out: list[Path] = []
        for nm in os.listdir(self.raw):
            out.append(Path(osp.join(self.raw, nm)))
        return out

    def stat(self) -> _StatResult:
        return _StatResult(osp.getsize(self.raw), osp.getmtime(self.raw))

    def read_text(self, encoding: str = "utf-8", errors: str = "strict") -> str:
        return self.read_bytes().decode(encoding, errors)

    def write_text(self, content: str, encoding: str = "utf-8", errors: str = "strict") -> int:
        return self.write_bytes(content.encode(encoding, errors))

    def read_bytes(self) -> bytes:
        with open(self.raw, "rb") as f:
            return f.read()

    def write_bytes(self, data: bytes) -> int:
        with open(self.raw, "wb") as f:
            return f.write(data)

    def unlink(self) -> None:
        os.remove(self.raw)

    def mkdir(self, parents: bool = False, exist_ok: bool = False) -> None:
        if parents:
            os.makedirs(self.raw, exist_ok)
            return
        if osp.isdir(self.raw):
            if exist_ok:
                return
            raise OSError("Directory already exists: " + self.raw)
        os.mkdir(self.raw)

    @staticmethod
    def cwd() -> Path:
        return Path(os.getcwd())

    @staticmethod
    def home() -> Path:
        return home()


def cwd() -> Path:
    return Path(os.getcwd())


def home() -> Path:
    h: str = os.getenv("USERPROFILE", "")
    if len(h) == 0:
        h = os.getenv("HOME", "")
    if len(h) == 0:
        h = os.getcwd()
    return Path(h)
