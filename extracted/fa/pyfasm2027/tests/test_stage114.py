"""Stage 114 tests: socket.gethostbyname, time.localtime/gmtime, autocontrast, np.nanmax/cross."""

from __future__ import annotations

import os
import subprocess
import time as py_time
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
def test_stage114_browser_48_milestone_win64(tmp_path: Path) -> None:
    ts = 1735689599.0  # 2024-12-31 23:59:59 UTC
    gt = py_time.gmtime(ts)

    out = _build_and_run(
        tmp_path,
        "s114_all",
        f"""
import io
import ipaddress
import math
import socket
import time
import urllib.request
import zipfile
import zlib
import numpy as np
from PIL import Image, ImageOps

def main() -> None:
    lh: str = socket.gethostbyname("localhost")
    ip: str = socket.gethostbyname("192.0.2.7")
    miss_ok: bool = False
    try:
        socket.gethostbyname("nonexistent.invalid")
    except OSError:
        miss_ok = True
    st: time.struct_time = time.localtime({ts})
    img: Image.Image = Image.Image("RGBA", 2, 1, 0)
    img.putpixel_packed(0, 0, Image.pack_rgba(50, 100, 150, 200))
    img.putpixel_packed(1, 0, Image.pack_rgba(150, 200, 250, 200))
    ac: Image.Image = ImageOps.autocontrast(img)
    p0: int = ac.getpixel_packed(0, 0)
    p1: int = ac.getpixel_packed(1, 0)
    arr: np.NdArray = np.zeros(4)
    arr.set(0, np.nan)
    arr.set(1, -2.5)
    arr.set(2, 7.5)
    arr.set(3, np.nan)
    all_nan: np.NdArray = np.full(2, np.nan)
    ax: np.NdArray = np.zeros(3)
    ax.set(0, 1.0)
    ay: np.NdArray = np.zeros(3)
    ay.set(1, 1.0)
    az: np.NdArray = np.cross(ax, ay)
    cz: np.NdArray = np.ascontiguousarray(az)
    ip_obj: ipaddress._BaseAddress = ipaddress.ip_address("10.0.0.1")
    co = zlib.compressobj(9, zlib.DEFLATED, -zlib.MAX_WBITS)
    zraw: bytes = co.compress(b"hello ") + co.compress(b"zlib") + co.flush()
    zdec: bytes = zlib.decompress(zraw, -zlib.MAX_WBITS)
    _num_ref: np.floating | None = None
    _num_base: np.number | None = None
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({{}}),
        urllib.request.HTTPSHandler("ctx"),
    )
    if len(lh) < 0:
        _r = opener.open(urllib.request.Request("http://localhost"))
        print(_r.status)
    mn: np.NdArray = np.minimum(ax, ay)
    mx: np.NdArray = np.maximum(ax, ay)
    hs: np.NdArray = np.hstack([ax, ay])
    mat: np.NdArray = np.eye(2)
    mat.set2(0, 0, 2.0)
    mat.set2(1, 1, 4.0)
    minv: np.NdArray = np.linalg.inv(mat)
    br: io.BufferedReader = io.BufferedReader(b"xy")
    zerr: zlib.error = zlib.error("bad")
    bzf: zipfile.BadZipFile = zipfile.BadZipFile("corrupt")
    print(lh, ip, miss_ok)
    print(
        st.tm_year,
        st.tm_mon,
        st.tm_mday,
        st.tm_hour,
        st.tm_min,
        st.tm_sec,
        st.tm_wday,
        st.tm_yday,
    )
    print((p0 >> 24) & 255, (p0 >> 16) & 255, (p1 >> 16) & 255, (p1 >> 8) & 255, p1 & 255)
    print(
        np.nanmax(arr),
        np.nanmin(arr),
        math.isnan(np.nanmax(all_nan)),
        np.isfinite(1.0),
        np.isfinite(np.nan),
    )
    print(cz.get(0), cz.get(1), cz.get(2), ip_obj.version, zdec.decode("ascii"))
    print(
        zipfile.ZIP_BZIP2,
        zipfile.ZIP_LZMA,
        mn.get(0),
        mx.get(0),
        mx.get(1),
        hs.size(),
        minv.get2(0, 0),
        minv.get2(1, 1),
        br.read(1).decode("ascii"),
        zerr.msg,
        bzf.msg,
    )

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    lines = out.splitlines()
    assert lines[0] == "127.0.0.1 192.0.2.7 True"
    assert (
        lines[1]
        == f"{gt.tm_year} {gt.tm_mon} {gt.tm_mday} {gt.tm_hour} {gt.tm_min} "
        f"{gt.tm_sec} {gt.tm_wday} {gt.tm_yday}"
    )
    assert lines[2] == "200 0 255 255 255"
    assert lines[3] == "7.5 -2.5 True True False"
    assert lines[4] == "0.0 0.0 1.0 4 hello zlib"
    assert lines[5] == "12 14 0.0 1.0 1.0 6 0.5 0.25 x bad corrupt"


def test_stage114_linux64_cross_compile() -> None:
    src = """
import socket
import time
import numpy as np
from PIL import Image, ImageOps

def main() -> None:
    st: time.struct_time = time.gmtime(0.0)
    img: Image.Image = ImageOps.autocontrast(Image.Image("RGBA", 2, 1, 0))
    v: np.NdArray = np.zeros(3)
    v.set(0, 1.0)
    print(
        socket.gethostbyname("127.0.0.1"),
        st.tm_year,
        img.width,
        np.nanmax(v),
        np.cross(v, v).get(2),
    )
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s114_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
