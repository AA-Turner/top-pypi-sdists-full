"""Stage 273 tests: str.replace(count), bytes.split(sep, maxsplit), os.path.commonpath,
Path helpers/truediv, Optional[bytes] narrowing, Optional[Any] isinstance + Any unpacking,
forward binary file.seek(SEEK_CUR), Qt6 synthesized super().__init__(), typed QSettings,
QListWidgetItem.setDataInt/icon, QMediaMetaData, QMenu, optional-import flag pruning, and
per-function float(str) scoping fix (Win64 strict + compat + Linux64).
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
) -> subprocess.CompletedProcess[str]:
    entry = tmp_path / f"{name}.py"
    exe = tmp_path / f"{name}.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage273_strict_str_replace_bytes_split_path_os(tmp_path: Path) -> None:
    src = """
import os
import queue
import socket
import subprocess
from pathlib import Path


def maybe_bytes(flag: bool) -> bytes | None:
    if flag:
        return b"abc"
    return None


def main() -> None:
    s: str = "2026:12:27 10:20:30"
    print(s.replace(":", "-", 2))
    print(s.replace(":", "-", 0))
    print(s.replace(":", "-", -1))
    print("abc".replace("", "-", 2))

    raw: bytes = b"alpha\\x00beta\\x00gamma"
    p1: list[bytes] = raw.split(b"\\x00", 1)
    print(len(p1), p1[0].decode("ascii"), len(p1[1]))
    p2: list[bytes] = raw.split(b"\\x00")
    print(len(p2), p2[2].decode("ascii"))
    try:
        _bad: list[bytes] = raw.split(b"")
        print("NOERR")
    except ValueError:
        print("EMPTY_SEP_ERR")

    print(os.path.commonpath(["C:/a/b/c", "C:/a/b/d"]))
    p: Path = Path("C:/tmp/demo.jpeg")
    print(p.is_absolute(), Path("rel.txt").is_absolute(), p.with_suffix(".png").raw)

    b: bytes | None = maybe_bytes(True)
    if b is not None:
        print(len(b))

    hn: str = socket.gethostname()
    _te: subprocess.TimeoutExpired = subprocess.TimeoutExpired("cmd", 1.0)
    _qf: queue.Full = queue.Full()
    _st: socket.timeout = socket.timeout("to")
    print(len(hn) > 0, _te.timeout == 1.0, _qf is not None, len(_st.msg) > 0)


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s273_strict", src, compat=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "2026-12-27 10:20:30",
        "2026:12:27 10:20:30",
        "2026-12-27 10-20-30",
        "abc",
        "2 alpha 10",
        "3 gamma",
        "EMPTY_SEP_ERR",
        "C:/a/b",
        "True False C:/tmp/demo.png",
        "3",
        "True True True True",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage273_compat_qt_any_seek_scoping_and_flags(tmp_path: Path) -> None:
    sample_bin = tmp_path / "sample.bin"
    sample_bin.write_bytes(b"HEAD1234SKIP__TAIL")
    src = f"""
import json
import os
from pathlib import Path
from typing import Any, Dict

try:
    import nonexistent_optional_pkg_stage273  # type: ignore[import-not-found]
    HAS_OPT = True
except Exception:
    HAS_OPT = False

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtMultimedia import QMediaMetaData
from PyQt6.QtWidgets import QListWidgetItem, QMenu, QWidget
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtCore import QSettings, pyqtSignal


def uses_str_h() -> float:
    h = "3.5"
    return float(h)


def uses_int_h(h: int) -> float:
    return float(h) / 2.0


def build_tags() -> Dict[int, Any]:
    tags: Dict[int, Any] = {{}}
    tags[1] = "2026:12:27 08:09:10"
    tags[2] = (1, 125)
    tags[3] = 400
    return tags


class VideoProbe(QVideoWidget):
    doubleClicked = pyqtSignal()


def main() -> None:
    if HAS_OPT:
        print(nonexistent_optional_pkg_stage273.missing_fn())
    print("OPT", HAS_OPT)
    print("SCOPING", uses_str_h(), uses_int_h(5))

    tags = build_tags()
    dt = tags.get(1)
    if isinstance(dt, str) and dt:
        print("DT", dt.replace(":", "-", 2))
    exp = tags.get(2)
    if isinstance(exp, tuple) and exp[1] > 0:
        num, den = exp
        print("EXP", num, den)
    miss = tags.get(999)
    print("MISS", isinstance(miss, tuple), isinstance(miss, int))

    with open(r"{sample_bin}", "rb") as f:
        head = f.read(4)
        f.seek(4, os.SEEK_CUR)
        f.seek(6, os.SEEK_CUR)
        tail = f.read(4)
        print("SEEK", head.decode("ascii"), tail.decode("ascii"))

    raw_list = json.loads('["a.txt", "b.txt"]')
    joined: Path = Path("dir") / Path("file.txt")
    print("PATH", len(set(raw_list)), joined.name)

    vp = VideoProbe()
    print("VP_INIT", len(vp.child_widgets), vp.has_bg)

    s = QSettings("TestOrg", "TestApp")
    s.setValue("flag", True)
    s.setValue("vol", 80)
    s.setValue("raw", b"xy")
    print(
        "SET",
        s.value("flag", False, type=bool),
        s.value("vol", 0, type=int),
        len(s.value("raw")),
    )

    it = QListWidgetItem("track")
    it.setData(Qt.ItemDataRole.UserRole, 7)
    ic = QIcon(QPixmap(16, 16))
    it.setIcon(ic)
    print("ITEM", it.data(Qt.ItemDataRole.UserRole), it.icon().isNull())

    md = QMediaMetaData()
    print("MD", md.value(QMediaMetaData.Key.CoverArtImage) is None)

    m = QMenu()
    act = m.addAction("Open")
    print("MENU", act.text(), m.exec() is None)


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s273_compat", src, compat=True)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "OPT False",
        "SCOPING 3.5 2.5",
        "DT 2026-12-27 08:09:10",
        "EXP 1 125",
        "MISS False False",
        "SEEK HEAD TAIL",
        "PATH 2 file.txt",
        "VP_INIT 0 True",
        "SET True 80 2",
        "ITEM 7 True",
        "MD True",
        "MENU Open True",
    ]


def test_stage273_linux64_elf64_cross_compile(tmp_path: Path) -> None:
    src = """
import os
from pathlib import Path


def main() -> None:
    s: str = "a:b:c:d"
    print(s.replace(":", "-", 2))
    raw: bytes = b"x,y,z"
    parts: list[bytes] = raw.split(b",", 1)
    print(len(parts))
    print(os.path.commonpath(["/tmp/a/b", "/tmp/a/c"]))
    print(Path("/tmp/x.jpg").with_suffix(".png").raw)


if __name__ == "__main__":
    main()
"""
    _ir, res = compile_to_asm(src, target="linux64", sdk_path=SDK_DIR, compat=False)
    assert "format ELF64" in res.asm
    assert "_rt_str_find" in res.asm
