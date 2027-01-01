"""Stage 123 tests: compat Callable & A|B unions -> Any, int/float(Any), str/dict/list on Any."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = True,
) -> subprocess.CompletedProcess[str]:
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
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage123_callable_union_int_float_methods_on_any_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s123_all",
        """
from typing import Any, Callable, Union

def take_cb(cb: Callable[[int, str], None], x: int | str, u: Union[int, float, str]) -> int:
    _c: Any = cb
    if isinstance(x, str):
        return len(x)
    return int(x) + int(u)

def fmt_any(v: Any) -> str:
    if isinstance(v, float):
        if v == int(v):
            return str(int(v))
    return str(v)

def main() -> None:
    a_i: Any = 42
    a_b: Any = True
    a_f: Any = 3.9
    a_s: Any = "123"
    a_txt: Any = "  Hello FASM  "
    a_d: Any = {"k": 7}
    a_l: Any = [1]
    a_l.append(2)
    print(int(a_i), int(a_b), int(a_f), int(a_s))
    print(float(a_i), float(a_b), float(a_f))
    print(a_txt.strip().startswith("Hello"), a_txt.strip().upper(), a_d.get("k"), len(a_l))
    print(fmt_any(5.0), take_cb(None, 10, 4.7), take_cb(None, "abcd", 0))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "42 1 3 123",
        "42.0 1.0 3.9",
        "True HELLO FASM 7 2",
        "5 14 4",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage123_any_int_and_method_type_errors_win64(tmp_path: Path) -> None:
    proc_i = _build_and_run(
        tmp_path,
        "s123_err_i",
        """
from typing import Any

def main() -> None:
    x: Any = None
    print(int(x))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc_i.returncode == 43
    proc_m = _build_and_run(
        tmp_path,
        "s123_err_m",
        """
from typing import Any

def main() -> None:
    x: Any = 77
    print(x.startswith("7"))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc_m.returncode == 43


def test_stage123_strict_rejects_callable_and_non_optional_union() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            "from typing import Callable\ndef f(cb: Callable[[int], int]) -> int:\n    return 0\n",
            filename="s123_strict_cb.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            "def f(x: int | str) -> int:\n    return 0\n",
            filename="s123_strict_u.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage123_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any, Callable, Union

def main() -> None:
    v: Union[int, float, str] = 9.0
    cb: Callable[[str], None] = None
    _c: Any = cb
    s: Any = "hi"
    print(int(v), float(True), s.startswith("h"))
"""
    py_path = tmp_path / "s123_l64.py"
    out_path = tmp_path / "s123_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s123_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
    if HAS_WIN64_FASM:
        res = build_file(
            py_path,
            out_path,
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=True,
        )
        assert res.assemble_result.output_path.stat().st_size > 0
