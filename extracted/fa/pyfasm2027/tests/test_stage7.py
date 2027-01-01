"""Stage 7 tests: bytes/binary I/O, dynamic vtable polymorphism, multi-module imports, GUI demo."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import FrontendError

SDK_DIR = Path(__file__).resolve().parents[1] / "sdk"
GUI_DEMO = Path(__file__).resolve().parents[1] / "examples" / "gui_demo.py"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_win64(tmp_path: Path, name: str, src: str) -> subprocess.CompletedProcess[str]:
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
    )
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _compare_win64(tmp_path: Path, name: str, src: str) -> None:
    nat = _build_win64(tmp_path, name, src)
    assert nat.returncode == 0, f"native failed ({nat.returncode}): {nat.stderr}"
    py_path = tmp_path / f"{name}.py"
    cpy = subprocess.run(
        [sys.executable, str(py_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    assert nat.stdout == cpy.stdout


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_bytes_and_binary_file_io(tmp_path: Path) -> None:
    bin_path = (tmp_path / "blob.bin").as_posix()
    src = f"""
def main() -> None:
    a: bytes = b"hi\\x00\\xff"
    b: bytes = b"\\n\\t\\\\'"
    c: bytes = a + b
    print(a, len(a), a[0], a[2], a[-1], bool(a), bool(b""))
    print(c, c == a + b, c != a)
    print(b"'\\"'", b'with"dq')
    print(c[1:4], a[::-1])
    xs: list[bytes] = [b"x\\x01", b"y"]
    print(xs)
    with open("{bin_path}", "wb") as fw:
        n: int = fw.write(a)
        print("wb", n)
    with open("{bin_path}", "ab") as fa:
        fa.write(b)
    with open("{bin_path}", "rb") as fr:
        loaded: bytes = fr.read()
        print("eq", loaded == c, len(loaded), loaded)

if __name__ == "__main__":
    main()
"""
    _compare_win64(tmp_path, "bytes7", src)
    assert (tmp_path / "blob.bin").read_bytes() == b"hi\x00\xff\n\t\\'"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_dynamic_vtable_polymorphism(tmp_path: Path) -> None:
    src = """
class Animal:
    name: str
    def __init__(self, name: str) -> None:
        self.name = name
    def __str__(self) -> str:
        return f"Animal({self.name})"
    def speak(self) -> str:
        return f"{self.name}:..."

class Dog(Animal):
    loud: bool
    def __init__(self, name: str, loud: bool) -> None:
        super().__init__(name)
        self.loud = loud
    def __str__(self) -> str:
        return f"Dog({self.name})"
    def speak(self) -> str:
        base_s: str = super().speak()
        return f"{base_s}WOOF" if self.loud else base_s

class Cat(Animal):
    def __init__(self, name: str) -> None:
        super().__init__(name)
    def speak(self) -> str:
        return f"{self.name}:meow"

def announce(a: Animal) -> str:
    return f"{a}=>{a.speak()}"

def main() -> None:
    a: Animal = Animal("Pet")
    d: Dog = Dog("Rex", True)
    c: Cat = Cat("Mimi")
    print(announce(a))
    print(announce(d))
    print(announce(c))

if __name__ == "__main__":
    main()
"""
    _compare_win64(tmp_path, "vtable7", src)

    # Standalone classes must stay vtable-free (zero overhead).
    _, standalone_asm = compile_to_asm(
        "class Solo:\n    x: int\n    def __init__(self, x: int) -> None:\n        self.x = x\n"
        "s: Solo = Solo(1)\nprint(s.x)\n",
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
    )
    assert "_vt_Solo" not in standalone_asm.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_multimodule_local_imports(tmp_path: Path) -> None:
    (tmp_path / "base_math.py").write_text(
        "def double(x: int) -> int:\n    return x * 2\n",
        encoding="utf-8",
    )
    (tmp_path / "models.py").write_text(
        "from dataclasses import dataclass\n"
        "from base_math import double\n\n"
        "@dataclass\n"
        "class Box:\n"
        "    val: int\n"
        "    def doubled(self) -> int:\n"
        "        return double(self.val)\n",
        encoding="utf-8",
    )
    main_py = tmp_path / "app.py"
    main_py.write_text(
        "from base_math import double as dbl\n"
        "import models\n\n"
        "def main() -> None:\n"
        "    b: models.Box = models.Box(7)\n"
        "    print(b, b.doubled(), dbl(5))\n\n"
        "if __name__ == '__main__':\n"
        "    main()\n",
        encoding="utf-8",
    )
    res = build_file(
        main_py,
        tmp_path / "app.exe",
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    nat = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    assert nat.stdout == "mod_models__Box(val=7) 14 10\n"


def test_circular_local_import_rejected(tmp_path: Path) -> None:
    a = tmp_path / "a.py"
    b = tmp_path / "b.py"
    a.write_text("from b import fb\ndef fa() -> int:\n    return fb()\n", encoding="utf-8")
    b.write_text("from a import fa\ndef fb() -> int:\n    return fa()\n", encoding="utf-8")
    with pytest.raises(FrontendError, match="Circular import"):
        compile_to_asm(a.read_text(encoding="utf-8"), filename=str(a), sdk_path=SDK_DIR)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_gui_demo_assembles_valid_pe64(tmp_path: Path) -> None:
    exe_path = tmp_path / "gui_demo.exe"
    res = build_file(
        GUI_DEMO,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    asm = res.emit_result.asm
    assert "ui_fluent.inc" in asm
    assert "USER32.DLL" in asm
    assert "DWMAPI.DLL" in asm
    assert res.assemble_result.output_path.read_bytes()[:2] == b"MZ"


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage7_cross_assembles_elf64(tmp_path: Path) -> None:
    (tmp_path / "hlp.py").write_text(
        "class Base:\n"
        "    x: int\n"
        "    def __init__(self, x: int) -> None:\n"
        "        self.x = x\n"
        "    def val(self) -> int:\n"
        "        return self.x\n",
        encoding="utf-8",
    )
    main_py = tmp_path / "main7.py"
    src = (
        "from hlp import Base\n"
        "class Sub(Base):\n"
        "    def __init__(self, x: int) -> None:\n"
        "        super().__init__(x)\n"
        "    def val(self) -> int:\n"
        "        return super().val() * 10\n"
        "def run_poly(b: Base) -> int:\n"
        "    return b.val()\n"
        "def main() -> None:\n"
        "    s: Sub = Sub(3)\n"
        "    print(run_poly(s))\n"
        "    raw: bytes = b'ab\\x00c' + b'd'\n"
        "    print(raw, len(raw), raw[2], raw[::-1])\n"
        "    with open('/tmp/b.bin', 'wb') as f:\n"
        "        f.write(raw)\n"
        "    with open('/tmp/b.bin', 'rb') as r:\n"
        "        print(r.read() == raw)\n"
    )
    main_py.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src, filename=str(main_py), target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage7_elf", source_map=emit_res.source_map, use_cache=False
    )
    data = res.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2
