"""Stage 292 tests: pure-FASM `zipfile` (`ZIP_STORED`/`ZIP_DEFLATED`/`ZIP_BZIP2`/
`ZIP_LZMA`, `compresslevel`, `allowZip64`, `ZipFile.write`) with bidirectional
CPython interop, plus `--compat` local `**dict` call unpacking and
`d.update(kwargs)` + `super().__init__(..., **d)` forwarding.
"""

from __future__ import annotations

import os
import subprocess
import zipfile as host_zipfile
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()
HAS_LINUX64_FASM = HAS_WIN64_FASM or (SDK_DIR / "bin" / "fasm").is_file()


def _build_win64(tmp_path: Path, name: str, src: str, *, compat: bool = False) -> Path:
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
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage292_zipfile_all_methods_interop_win64(tmp_path: Path) -> None:
    payload = b"Pure FASM zipfile interop payload! " * 40
    utf8_bytes = "Привет, мир! ₽ € ₸ ₴\n".encode()
    sample_file = tmp_path / "sample.bin"
    sample_file.write_bytes(payload)

    methods = (
        ("stored", host_zipfile.ZIP_STORED),
        ("deflated", host_zipfile.ZIP_DEFLATED),
        ("bzip2", host_zipfile.ZIP_BZIP2),
        ("lzma", host_zipfile.ZIP_LZMA),
    )
    for m_name, m_id in methods:
        with host_zipfile.ZipFile(tmp_path / f"cp_{m_name}.zip", "w", compression=m_id) as zf:
            zf.writestr("rep.txt", payload)
            zf.writestr("utf8.txt", utf8_bytes)
            zf.writestr("empty.bin", b"")

    tmp_p = tmp_path.as_posix()
    src = f"""
import zipfile


def main() -> int:
    base: str = "{tmp_p}"
    rep_exp: bytes = b"Pure FASM zipfile interop payload! " * 40
    empty_exp: bytes = b""

    for nm in ["stored", "deflated", "bzip2", "lzma"]:
        with zipfile.ZipFile(base + "/cp_" + nm + ".zip", "r") as zr:
            r1: bytes = zr.read("rep.txt")
            r2: bytes = zr.read("utf8.txt")
            r3: bytes = zr.read("empty.bin")
            if r1 != rep_exp:
                print("CP_REP_FAIL", nm, len(r1))
                return 1
            if r3 != empty_exp:
                print("CP_EMP_FAIL", nm, len(r3))
                return 2
            print("CP_OK", nm, len(r1), len(r2))

    # Write in all 4 methods + ZipFile.write()
    m_ids: list[int] = [
        zipfile.ZIP_STORED,
        zipfile.ZIP_DEFLATED,
        zipfile.ZIP_BZIP2,
        zipfile.ZIP_LZMA,
    ]
    m_nms: list[str] = ["stored", "deflated", "bzip2", "lzma"]
    i: int = 0
    while i < 4:
        out_p: str = base + "/fasm_" + m_nms[i] + ".zip"
        with zipfile.ZipFile(out_p, "w", m_ids[i], True, 9) as zw:
            zw.write(base + "/sample.bin", "rep.txt")
            zw.writestr("msg.txt", "Привет, ZIP!")
            zw.writestr_bytes("empty.bin", b"")
        with zipfile.ZipFile(out_p, "r") as zr2:
            if zr2.read("rep.txt") != rep_exp:
                print("RT_FAIL", m_nms[i])
                return 3
            if zr2.read("empty.bin") != empty_exp:
                print("RT_EMP_FAIL", m_nms[i])
                return 4
        i += 1
    print("ALL_WRITTEN", 4)
    return 0


main()
"""
    exe = _build_win64(tmp_path, "s292_zip", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert f"CP_OK stored {len(payload)} {len(utf8_bytes)}" in lines
    assert f"CP_OK deflated {len(payload)} {len(utf8_bytes)}" in lines
    assert f"CP_OK bzip2 {len(payload)} {len(utf8_bytes)}" in lines
    assert f"CP_OK lzma {len(payload)} {len(utf8_bytes)}" in lines
    assert "ALL_WRITTEN 4" in lines

    for m_name, m_id in methods:
        zpath = tmp_path / f"fasm_{m_name}.zip"
        with host_zipfile.ZipFile(zpath, "r") as zf:
            info = zf.getinfo("rep.txt")
            assert info.compress_type == m_id, (m_name, info.compress_type)
            assert zf.read("rep.txt") == payload
            assert zf.read("msg.txt").decode("utf-8") == "Привет, ZIP!"
            assert zf.read("empty.bin") == b""
            if m_id in (host_zipfile.ZIP_BZIP2, host_zipfile.ZIP_LZMA):
                assert info.compress_size < len(payload) // 4, (m_name, info.compress_size)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage292_compat_kwargs_dict_and_super_forward_win64(tmp_path: Path) -> None:
    sample_file = tmp_path / "in.txt"
    sample_file.write_bytes(b"Hello kwargs! " * 30)
    tmp_p = tmp_path.as_posix()

    src = f"""
import zipfile
from typing import Any, Dict, Optional


class Base:
    def __init__(
        self,
        parent: int,
        bg: str = "",
        bd: int = 0,
        highlightbackground: str = "",
        highlightthickness: int = 0,
    ) -> None:
        self.parent = parent
        self.bg = bg
        self.bd = bd
        self.hbg = highlightbackground
        self.ht = highlightthickness


class Btn(Base):
    def __init__(
        self,
        parent: int,
        bg: str = "#111",
        border_color: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        frame_kw: Dict[str, Any] = {{"bg": bg, "bd": 0}}
        if border_color:
            frame_kw["highlightbackground"] = border_color
            frame_kw["highlightthickness"] = 1
        frame_kw.update(kwargs)
        super().__init__(parent, **frame_kw)


def pack_zip(out_p: str, in_p: str, compression: int) -> None:
    kwargs: Dict[str, Any] = {{"compression": compression}}
    if compression in (zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2):
        kwargs["compresslevel"] = 9
    with zipfile.ZipFile(out_p, "w", **kwargs) as zf:
        zf.write(in_p, arcname="in.txt")


def main() -> int:
    b1 = Btn(7, border_color="#F00")
    b2 = Btn(9)
    print("BTN", b1.parent, b1.bg, b1.hbg, b1.ht, b2.parent, b2.hbg, b2.ht)
    pack_zip("{tmp_p}/kw_bz2.zip", "{tmp_p}/in.txt", zipfile.ZIP_BZIP2)
    pack_zip("{tmp_p}/kw_lzma.zip", "{tmp_p}/in.txt", zipfile.ZIP_LZMA)
    return 0


main()
"""
    exe = _build_win64(tmp_path, "s292_kw", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout.strip() == "BTN 7 #111 #F00 1 9  0"

    for nm, mid in (("kw_bz2.zip", host_zipfile.ZIP_BZIP2), ("kw_lzma.zip", host_zipfile.ZIP_LZMA)):
        with host_zipfile.ZipFile(tmp_path / nm, "r") as zf:
            assert zf.getinfo("in.txt").compress_type == mid
            assert zf.read("in.txt") == b"Hello kwargs! " * 30


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="Linux64 FASM not available")
def test_stage292_linux64_elf(tmp_path: Path) -> None:
    lin_src = """
import zipfile


def main() -> int:
    with zipfile.ZipFile("/tmp/s292_bz.zip", "w", zipfile.ZIP_BZIP2, True, 9) as zf:
        zf.writestr("a.txt", "hello")
    with zipfile.ZipFile("/tmp/s292_lz.zip", "w", zipfile.ZIP_LZMA) as zf2:
        zf2.writestr("b.txt", "world")
    print(1)
    return 0


main()
"""
    ls = tmp_path / "s292_linux.py"
    ls.write_text(lin_src, encoding="utf-8")
    lo = tmp_path / "s292_linux"
    build_file(
        ls,
        lo,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    data = lo.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2
    assert len(data) > 4096
