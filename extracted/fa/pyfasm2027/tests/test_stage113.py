"""Stage 113 tests: ImageOps.colorize, np.abs/argmin/argmax/eye/linalg.norm, getmtime, socket."""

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
def test_stage113_pil_numpy_os_socket_win64(tmp_path: Path) -> None:
    sample = tmp_path / "f.bin"
    sample.write_bytes(b"abc")
    sample_s = str(sample).replace("\\", "/")

    out = _build_and_run(
        tmp_path,
        "s113_all",
        f"""
import os
import socket
import numpy as np
from PIL import Image, ImageOps

def main() -> None:
    img: Image.Image = Image.Image("L", 2, 1, 0)
    img.putpixel_packed(0, 0, Image.pack_rgba(0, 0, 0, 255))
    img.putpixel_packed(1, 0, Image.pack_rgba(255, 255, 255, 255))
    col: Image.Image = ImageOps.colorize(img, "#102030", "#a0b0c0")
    p0: int = col.getpixel_packed(0, 0)
    p1: int = col.getpixel_packed(1, 0)
    v: np.NdArray = np.zeros(3)
    v.set(0, -3.0)
    v.set(1, 4.0)
    v.set(2, 0.0)
    av: np.NdArray = np.abs(v)
    nrm: float = np.linalg.norm(v)
    eye_m: np.NdArray = np.eye(2)
    mt: float = os.path.getmtime("{sample_s}")
    uid: int = os.geteuid()
    ai_v4 = socket.getaddrinfo("127.0.0.1", 8080, socket.AF_INET)
    ai_lh = socket.getaddrinfo("localhost", 443, socket.AF_UNSPEC)
    to: socket.timeout = socket.timeout("t")
    print((p0 >> 16) & 255, (p0 >> 8) & 255, p0 & 255, (p1 >> 16) & 255, (p1 >> 8) & 255, p1 & 255)
    print(av.get(0), np.argmin(v), np.argmax(v), nrm, eye_m.get2(1, 1), eye_m.get2(0, 1))
    print(mt > 0.0, uid == 1000, ai_v4[0][4][0], ai_v4[0][4][1], len(ai_lh), to.msg)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    lines = out.splitlines()
    assert lines[0] == "16 32 48 160 176 192"
    assert lines[1] == "3.0 0 1 5.0 1.0 0.0"
    assert lines[2] == "True True 127.0.0.1 8080 2 t"


def test_stage113_linux64_cross_compile() -> None:
    src = """
import os
import socket
import numpy as np
from PIL import Image, ImageOps

def main() -> None:
    img: Image.Image = ImageOps.colorize(Image.Image("L", 1, 1, 0), "#000000", "#ffffff")
    v: np.NdArray = np.zeros(2)
    v.set(0, -3.0)
    v.set(1, 4.0)
    print(
        img.width,
        np.linalg.norm(v),
        np.abs(v).get(0),
        os.geteuid(),
        len(socket.getaddrinfo("localhost", 80)),
    )
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s113_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
