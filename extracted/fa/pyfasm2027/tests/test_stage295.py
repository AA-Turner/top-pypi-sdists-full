"""Stage 295 tests: GUI callback/widget lowering, GzipFile.read(size), bytes.count,
O(n log n) stable list.sort(key=keys.__getitem__), Counter(Any) on list[int]/bytes,
and lossless byte-wise XOR lowering for int.from_bytes/to_bytes.
"""

from __future__ import annotations

import gzip as py_gzip
import os
import subprocess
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
def test_stage295_bytes_count_merge_sort_gzip_chunks_win64(tmp_path: Path) -> None:
    gz_path = tmp_path / "chunked.gz"
    payload = b"Hello, streaming GzipFile! " * 50
    gz_path.write_bytes(py_gzip.compress(payload, compresslevel=9))
    gz_s = gz_path.as_posix()

    src = f"""
import gzip


def main() -> int:
    # 1. bytes.count(int) and bytes.count(bytes)
    b: bytes = b"ababaaba"
    c_int: int = b.count(97)
    c_sub: int = b.count(b"aba")
    c_emp: int = b.count(b"")
    c_zero: int = b"".count(0)
    print("CNT", c_int, c_sub, c_emp, c_zero)

    # 2. Stable O(n log n) list.sort(key=keys.__getitem__)
    keys: list[int] = [30, 10, 20, 10, 30, 5, 20]
    idx: list[int] = [0, 1, 2, 3, 4, 5, 6]
    idx.sort(key=keys.__getitem__)
    print("SORT", idx[0], idx[1], idx[2], idx[3], idx[4], idx[5], idx[6])

    # 3. GzipFile.read(size) chunked reading
    exp: bytes = b"Hello, streaming GzipFile! " * 50
    acc: list[int] = []
    with gzip.open("{gz_s}", "rb") as gf:
        while True:
            ch: bytes = gf.read(113)
            if len(ch) == 0:
                break
            acc.extend(ch)
    got: bytes = bytes(acc)
    print("GZIP_OK", got == exp, len(got))
    return 0


main()
"""
    exe = _build_win64(tmp_path, "s295_core", src, compat=False)
    p = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    lines = [ln.strip() for ln in p.stdout.splitlines()]
    assert lines[0] == "CNT 5 2 9 0"
    assert lines[1] == "SORT 5 1 3 2 6 0 4"
    assert lines[2] == f"GZIP_OK True {len(payload)}"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage295_counter_any_xor_and_gui_callbacks_win64(tmp_path: Path) -> None:
    src = """
from collections import Counter
from typing import Any, Callable
import tkinter as tk
from tkinter import ttk, font as tkfont


def count_any(seq: Any) -> int:
    c = Counter(seq)
    return len(c)


def xor_32(a: bytes, b: bytes) -> bytes:
    out = bytearray(len(a))
    pos = 0
    total = len(a)
    while pos < total:
        n = min(32, total - pos)
        x = int.from_bytes(a[pos:pos + n], "big") ^ int.from_bytes(b[pos:pos + n], "big")
        out[pos:pos + n] = x.to_bytes(n, "big")
        pos += n
    return bytes(out)


class CustomBtn:
    def __init__(self, command: Callable[[], None], label: str = "") -> None:
        self.command = command
        self.label = label

    def click(self) -> None:
        self.command()

    def set_label(self, s: str) -> None:
        self.label = s


class DialogBox:
    def __init__(self) -> None:
        self.closed: bool = False

    def destroy(self) -> None:
        self.closed = True


class App:
    def __init__(self) -> None:
        self.clicks: int = 0
        self.last_closed: bool = False

    def on_go(self) -> None:
        self.clicks += 1

    def run_checks(self) -> int:
        # Required Callable[[], None] + local owner destroy + late-bound self-ref closure box
        b1 = CustomBtn(command=self.on_go, label="go")
        b1.click()
        dlg = DialogBox()
        b2 = CustomBtn(command=dlg.destroy, label="close")
        b2.click()
        self.last_closed = dlg.closed
        state = {"on": False}

        def toggle() -> None:
            state["on"] = not state["on"]
            btn_t.set_label("ON" if state["on"] else "OFF")

        btn_t = CustomBtn(command=toggle, label="OFF")
        btn_t.click()
        # ttk.Radiobutton with cb_owner + tkfont.Font(root=...) + winfo_fpixels
        root = tk.Tk()
        fp: float = root.winfo_fpixels("1i")
        fnt = tkfont.Font(root=root, family="Segoe UI", size=-14, weight="bold")
        rb = ttk.Radiobutton(root, text="A", value="a", cb_owner=root)
        _ = fnt.measure("abc")
        _ = rb.value
        print("GUI_OK", self.clicks, self.last_closed, btn_t.label, int(fp))
        return 0


def main() -> int:
    print("CNT_ANY", count_any(b"ababa"), count_any([1, 2, 1, 3, 2]))
    a = bytes([0xFF if i % 2 == 0 else 0xA5 for i in range(40)])
    b = bytes([0x0F if i % 3 == 0 else 0x5A for i in range(40)])
    x = xor_32(a, b)
    rt = xor_32(x, b)
    print("XOR_OK", rt == a, x[0], x[39])
    app = App()
    return app.run_checks()


main()
"""
    exe = _build_win64(tmp_path, "s295_compat", src, compat=True)
    p = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    lines = [ln.strip() for ln in p.stdout.splitlines()]
    assert lines[0] == "CNT_ANY 2 3"
    assert lines[1] == f"XOR_OK True {0xFF ^ 0x0F} {0xA5 ^ 0x0F}"
    assert lines[2] == "GUI_OK 1 True ON 96"


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="FASM not available")
def test_stage295_linux64_cross_asm(tmp_path: Path) -> None:
    src = """
def main() -> int:
    b: bytes = b"ababa"
    k: list[int] = [3, 1, 2]
    idx: list[int] = [0, 1, 2]
    idx.sort(key=k.__getitem__)
    return b.count(97) + idx[0]


main()
"""
    py_path = tmp_path / "s295_l64.py"
    elf_path = tmp_path / "s295_l64"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        elf_path,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    assert res.assemble_result.output_path.read_bytes()[:4] == b"\x7fELF"
