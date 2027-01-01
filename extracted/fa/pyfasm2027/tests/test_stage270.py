"""Stage 270 tests: pure-Python stdlib modules `posixpath`, `stat`, `shlex`, `logging`,
and `QTextCursor` (`PyQt6`/`PySide6.QtGui`), plus Win64 strict E2E and Linux64 ELF64 check.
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
def test_stage270_stdlib_strict_win64(tmp_path: Path) -> None:
    src = """
import logging
import posixpath
import shlex
import stat
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QTextEdit


class MemHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(self.format(record))


def main() -> None:
    print(posixpath.join("/srv/ftp", "pub/file.txt"))
    print(posixpath.normpath("/a/b/../c/./d"))
    print(posixpath.dirname("/a/b/c.txt"), posixpath.basename("/a/b/c.txt"))
    print(posixpath.splitext("/a/b/archive.tar.gz")[1])

    mode_dir: int = stat.S_IFDIR | 0o755
    mode_file: int = stat.S_IFREG | 0o644
    print(stat.S_ISDIR(mode_dir), stat.S_ISLNK(mode_file), stat.filemode(mode_dir))
    print(stat.S_IMODE(mode_file), stat.filemode(mode_file))

    toks: list[str] = shlex.split('ls -la "my folder" \\'a b\\' x\\\\ y')
    print(len(toks), "|".join(toks))

    h = MemHandler()
    h.setFormatter(logging.Formatter("%(levelname)s:%(name)s:%(message)s"))
    lg = logging.getLogger("app")
    lg.setLevel(logging.WARNING)
    lg.addHandler(h)
    lg.info("hidden")
    lg.warning("shown")
    lg.error("boom")
    print(len(h.lines), h.lines[0], h.lines[1])

    te = QTextEdit("hi")
    te.moveCursor(QTextCursor.End)
    cur = te.textCursor()
    print(cur.movePosition(QTextCursor.Start))


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s270_strict", src, compat=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "/srv/ftp/pub/file.txt",
        "/a/c/d",
        "/a/b c.txt",
        ".gz",
        "True False drwxr-xr-x",
        "420 -rw-r--r--",
        "5 ls|-la|my folder|a b|x y",
        "2 WARNING:app:shown ERROR:app:boom",
        "True",
    ]


def test_stage270_linux64_cross_compile() -> None:
    src = """
import logging
import posixpath
import shlex
import stat


def main() -> None:
    lg = logging.getLogger("lin")
    lg.warning("ok")
    print(posixpath.join("/tmp", "a"), stat.filemode(stat.S_IFREG | 0o600), len(shlex.split("a b")))
"""
    _ir, res = compile_to_asm(src, target="linux64", sdk_path=SDK_DIR, compat=False)
    assert "format ELF64" in res.asm
    assert "mod_shlex__split" in res.asm
