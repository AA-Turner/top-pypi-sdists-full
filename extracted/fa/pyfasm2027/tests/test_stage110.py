"""Stage 110 tests: zipfile.is_zipfile, SHA-1/PBKDF2-SHA1, hmac sha1, OptionMenu, Qt6."""

from __future__ import annotations

import hashlib as py_hashlib
import hmac as py_hmac
import os
import subprocess
import zipfile as py_zipfile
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
) -> str:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage110_zip_sha1_hmac_tk_and_qt6_win64(tmp_path: Path) -> None:
    good_zip = tmp_path / "ok.zip"
    with py_zipfile.ZipFile(good_zip, "w") as zf:
        zf.writestr("hello.txt", "stage110")
    bad_file = tmp_path / "not.zip"
    bad_file.write_bytes(b"definitely not a zip archive 1234567890")
    missing_file = tmp_path / "nope.zip"

    good_s = str(good_zip).replace("\\", "/")
    bad_s = str(bad_file).replace("\\", "/")
    miss_s = str(missing_file).replace("\\", "/")

    exp_sha1_empty = py_hashlib.sha1(b"").hexdigest()
    exp_sha1_abc = py_hashlib.sha1(b"abc").hexdigest()
    exp_sha1_long = py_hashlib.sha1(b"a" * 128).hexdigest()
    exp_hmac_sha1 = py_hmac.new(b"key-1", b"msg-1", py_hashlib.sha1).hexdigest()
    exp_pbkdf2_sha1 = py_hashlib.pbkdf2_hmac("sha1", b"pw", b"salt", 10, dklen=24).hex()

    out = _build_and_run(
        tmp_path,
        "s110_all",
        f"""
import hashlib
import hmac
import tkinter as tk
import zipfile
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QColor, QLinearGradient, QPixmap
from PyQt6.QtWidgets import QDialogButtonBox, QGraphicsScene, QTextBrowser

def main() -> None:
    z1: bool = zipfile.is_zipfile("{good_s}")
    z2: bool = zipfile.is_zipfile("{bad_s}")
    z3: bool = zipfile.is_zipfile("{miss_s}")
    s0: str = hashlib.sha1(b"")
    s1: str = hashlib.sha1(b"abc")
    s2: str = hashlib.sha1(b"a" * 128)
    hs = hmac.new(b"key-1", b"msg-1", "sha1")
    dk: bytes = hashlib.pbkdf2_hmac("sha1", b"pw", b"salt", 10, 24)
    root = tk.Tk()
    var = tk.StringVar("opt1")
    om = tk.OptionMenu(root, var, "opt1", ["opt2", "opt3"])
    om.set("opt2")
    grad: QLinearGradient = QLinearGradient(0.0, 0.0, 100.0, 50.0)
    grad.setColorAt(0.0, QColor(255, 0, 0, 255))
    grad.setColorAt(1.0, QColor(0, 0, 255, 255))
    tb: QTextBrowser = QTextBrowser()
    tb.setOpenExternalLinks(True)
    tb.setHtml("<b>hi</b>")
    tb.setSource(QUrl("https://example.test"))
    scene: QGraphicsScene = QGraphicsScene()
    scene.setSceneRect(0.0, 0.0, 800.0, 600.0)
    scene.addPixmap(QPixmap(16, 16))
    bb: QDialogButtonBox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    print(z1, z2, z3)
    print(s0)
    print(s1)
    print(s2)
    print(hs.hexdigest(), hs.digest_size)
    print(dk.hex())
    print(om.get(), len(om.values), len(grad.stops()), grad.finalStop().x())
    print(tb.openExternalLinks(), tb.toHtml(), tb.source())
    print(len(scene.items()), scene.sceneRect().width(), bb.standardButtons())

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    lines = out.splitlines()
    assert lines[0] == "True False False"
    assert lines[1] == exp_sha1_empty
    assert lines[2] == exp_sha1_abc
    assert lines[3] == exp_sha1_long
    assert lines[4] == f"{exp_hmac_sha1} 20"
    assert lines[5] == exp_pbkdf2_sha1
    assert lines[6] == "opt2 3 2 100.0"
    assert lines[7] == "True <b>hi</b> https://example.test"
    assert lines[8] == f"1 800.0 {1024 | 4194304}"


def test_stage110_linux64_cross_compile() -> None:
    src = """
import hashlib
import hmac
import zipfile
from PyQt6.QtGui import QColor, QLinearGradient

def main() -> None:
    ok: bool = zipfile.is_zipfile("missing.zip")
    s: str = hashlib.sha1(b"abc")
    hs = hmac.new(b"k", b"m", "sha1")
    dk: bytes = hashlib.pbkdf2_hmac("sha1", b"pw", b"s", 2, 20)
    g: QLinearGradient = QLinearGradient(0.0, 0.0, 1.0, 1.0)
    g.setColorAt(0.5, QColor(1, 2, 3, 255))
    print(ok, len(s), len(hs.hexdigest()), len(dk), len(g.stops()))
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s110_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
