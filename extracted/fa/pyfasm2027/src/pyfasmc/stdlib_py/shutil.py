"""Pure-FASM compiled `shutil` stdlib module."""

from __future__ import annotations

import os
import tarfile
import zipfile
from io import BytesIO
from pathlib import Path

from _pyfasmc_native import os_disk_free, os_disk_total


class _DiskUsage:
    """Disk usage statistics matching `shutil.disk_usage()` named tuple fields."""

    total: int
    used: int
    free: int

    def __init__(self, total: int, used: int, free: int) -> None:
        self.total = total
        self.used = used
        self.free = free


def disk_usage(path: str) -> _DiskUsage:
    """Return real filesystem usage `(total, used, free)` in bytes for `path`."""
    total: int = os_disk_total(path)
    free: int = os_disk_free(path)
    used: int = total - free if total >= free else 0
    return _DiskUsage(total, used, free)


def copyfileobj(fsrc: BytesIO, fdst: BytesIO, length: int = 65536) -> None:
    """Copy stream contents in chunks from `fsrc` to `fdst`."""
    chunk_sz: int = length if length > 0 else 65536
    while True:
        buf: bytes = fsrc.read(chunk_sz)
        if len(buf) == 0:
            break
        fdst.write(buf)


def copyfile(src: str, dst: str) -> str:
    data: bytes = b""
    with open(src, "rb") as rf:
        data = rf.read()
    with open(dst, "wb") as wf:
        wf.write(data)
    return dst


def copy(src: str, dst: str) -> str:
    target: str = dst
    if os.path.isdir(dst):
        target = os.path.join(dst, os.path.basename(src))
    return copyfile(src, target)


def copy2(src: str, dst: str) -> str:
    return copy(src, dst)


def move(src: str, dst: str) -> str:
    out_path: str = copy(src, dst)
    os.remove(src)
    return out_path


def which(cmd: str) -> str:
    if len(cmd) == 0:
        return ""
    if ("/" in cmd or "\\" in cmd) and os.path.isfile(cmd):
        return cmd
    path_env: str = os.getenv("PATH", "")
    if len(path_env) == 0:
        return ""
    sep: str = ";" if os.name == "nt" else ":"
    dirs: list[str] = path_env.split(sep)
    exts: list[str] = [".exe", ".cmd", ".bat", ""] if os.name == "nt" else [""]
    for d in dirs:
        if len(d) == 0:
            continue
        for ext in exts:
            cand: str = os.path.join(d, cmd + ext)
            if os.path.isfile(cand):
                return cand
    return ""


def rmtree(path: str, ignore_errors: bool = False) -> None:
    """Recursively delete a directory tree using native `os.listdir` / `os.rmdir`."""
    if not os.path.exists(path):
        if ignore_errors:
            return
        raise OSError("Directory not found: " + path)
    if not os.path.isdir(path):
        if ignore_errors:
            try:
                os.remove(path)
            except Exception:
                return
            return
        os.remove(path)
        return
    entries: list[str] = os.listdir(path)
    for nm in entries:
        child: str = os.path.join(path, nm)
        if os.path.isdir(child):
            rmtree(child, ignore_errors)
        elif ignore_errors:
            try:
                os.remove(child)
            except Exception:
                _skip: int = 0
        else:
            os.remove(child)
    if ignore_errors:
        try:
            os.rmdir(path)
        except Exception:
            return
    else:
        os.rmdir(path)


def _is_safe_archive_path(member_name: str) -> bool:
    norm: str = member_name.replace("\\", "/")
    if len(norm) == 0 or norm.startswith("/"):
        return False
    if len(norm) >= 2 and norm[1] == ":":
        return False
    return all(seg != ".." for seg in norm.split("/"))


def _add_dir_to_zip(zf: zipfile.ZipFile, fs_dir: str, arc_prefix: str) -> None:
    entries: list[str] = sorted(os.listdir(fs_dir))
    for nm in entries:
        child_fs: str = os.path.join(fs_dir, nm)
        child_arc: str = nm if len(arc_prefix) == 0 else arc_prefix + "/" + nm
        if os.path.isdir(child_fs):
            _add_dir_to_zip(zf, child_fs, child_arc)
        else:
            zf.writestr_bytes(child_arc, Path(child_fs).read_bytes())  # type: ignore[attr-defined]


def _populate_tar(tf: tarfile.TarFile, src_root: str, arc_root: str) -> None:
    if os.path.isdir(src_root):
        entries: list[str] = sorted(os.listdir(src_root))
        for nm in entries:
            child_fs: str = os.path.join(src_root, nm)
            child_arc: str = nm if len(arc_root) == 0 else arc_root + "/" + nm
            tf.add(child_fs, child_arc)
    else:
        arc_s: str = arc_root if len(arc_root) > 0 else os.path.basename(src_root)
        tf.add(src_root, arc_s)


def make_archive(
    base_name: str,
    format_name: str,
    root_dir: str = ".",
    base_dir: str = ".",
) -> str:
    """Create a `.zip`, `.tar`, `.tar.gz`, `.tar.bz2`, or `.tar.xz` archive and return its path."""
    fmt: str = format_name.lower()
    src_root: str = root_dir if (base_dir == "." or len(base_dir) == 0) else os.path.join(
        root_dir, base_dir
    )
    arc_root: str = "" if (base_dir == "." or len(base_dir) == 0) else base_dir.replace("\\", "/")
    if fmt == "zip":
        out_path: str = base_name + ".zip"
        zf: zipfile.ZipFile = zipfile.ZipFile(out_path, "w")
        if os.path.isdir(src_root):
            _add_dir_to_zip(zf, src_root, arc_root)
        else:
            arc_single: str = arc_root if len(arc_root) > 0 else os.path.basename(src_root)
            zf.writestr_bytes(arc_single, Path(src_root).read_bytes())  # type: ignore[attr-defined]
        zf.close()
        return out_path
    if fmt == "gztar":
        out_path = base_name + ".tar.gz"
        with tarfile.open(out_path, "w:gz") as tf:
            _populate_tar(tf, src_root, arc_root)
        return out_path
    if fmt == "bztar":
        out_path = base_name + ".tar.bz2"
        with tarfile.open(out_path, "w:bz2") as tf:
            _populate_tar(tf, src_root, arc_root)
        return out_path
    if fmt == "xztar":
        out_path = base_name + ".tar.xz"
        with tarfile.open(out_path, "w:xz") as tf:
            _populate_tar(tf, src_root, arc_root)
        return out_path
    if fmt == "tar":
        out_path = base_name + ".tar"
        with tarfile.open(out_path, "w") as tf:
            _populate_tar(tf, src_root, arc_root)
        return out_path
    raise ValueError("Unknown archive format: " + format_name)


def unpack_archive(
    filename: str,
    extract_dir: str = ".",
    format_name: str = "",
) -> None:
    """Extract `.zip`, `.tar`, `.tar.gz`/`.tgz`, `.tar.bz2`/`.tbz2`/`.tbz`, or `.tar.xz`/`.txz`."""
    fmt: str = format_name.lower()
    if len(fmt) == 0:
        low: str = filename.lower()
        if low.endswith(".zip"):
            fmt = "zip"
        elif low.endswith(".tar.gz") or low.endswith(".tgz"):
            fmt = "gztar"
        elif low.endswith(".tar.bz2") or low.endswith(".tbz2") or low.endswith(".tbz"):
            fmt = "bztar"
        elif low.endswith(".tar.xz") or low.endswith(".txz"):
            fmt = "xztar"
        elif low.endswith(".tar"):
            fmt = "tar"
        else:
            raise ValueError("Unknown archive format for: " + filename)
    if fmt == "zip":
        os.makedirs(extract_dir, exist_ok=True)
        zf: zipfile.ZipFile = zipfile.ZipFile(filename, "r")
        names: list[str] = zf.namelist()
        for nm in names:
            if not _is_safe_archive_path(nm):
                raise ValueError("Unsafe path in zip archive: " + nm)
            dest: str = os.path.join(extract_dir, nm.replace("\\", "/"))
            if nm.endswith("/") or nm.endswith("\\"):
                os.makedirs(dest, exist_ok=True)
                continue
            parent: str = os.path.dirname(dest)
            if len(parent) > 0:
                os.makedirs(parent, exist_ok=True)
            Path(dest).write_bytes(zf.read(nm))
        zf.close()
        return
    if fmt == "tar" or fmt == "gztar" or fmt == "bztar" or fmt == "xztar":
        with tarfile.open(filename, "r:*") as tf:
            tf.extractall(extract_dir)
        return
    raise ValueError("Unknown archive format: " + format_name)


def copytree(src: str, dst: str, dirs_exist_ok: bool = False) -> str:
    """Recursively copy a directory tree from `src` to `dst`."""
    if not os.path.isdir(src):
        raise OSError("Source directory not found: " + src)
    os.makedirs(dst, exist_ok=dirs_exist_ok)
    entries: list[str] = os.listdir(src)
    for nm in entries:
        s_child: str = os.path.join(src, nm)
        d_child: str = os.path.join(dst, nm)
        if os.path.isdir(s_child):
            copytree(s_child, d_child, dirs_exist_ok)
        else:
            copyfile(s_child, d_child)
    return dst
