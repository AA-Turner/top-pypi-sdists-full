"""Stage 141 tests: recursive container-to-Any widening and Optional[Any] coercion."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError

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
def test_stage141_container_widening_and_optional_any_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s141_all",
        """
from typing import Any

def render(blocks: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for b in blocks:
        parts.append(str(b.get("type", "")) + ":" + str(b.get("text", "")))
    return "|".join(parts)

def accept_opt_str(s: str | None) -> str:
    return s if s is not None else "NONE"

def accept_str(s: str) -> str:
    return s

def main() -> None:
    raw = [{"type": "p", "text": "hello"}, {"type": "h", "text": "world"}]
    nums: list[int] = [1, 2, 3]
    any_nums: list[Any] = nums
    d_in: dict[str, int] = {"a": 7, "b": 9}
    d_any: dict[str, Any] = d_in
    oa_some: Any | None = "py"
    oa_none: Any | None = None
    print(
        render(raw),
        len(any_nums),
        any_nums[2],
        d_any["b"],
        accept_opt_str(oa_some),
        accept_opt_str(oa_none),
        accept_str(oa_some),
    )

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "p:hello|h:world 3 3 9 py NONE py"

    proc_err = _build_and_run(
        tmp_path,
        "s141_bad_none",
        """
from typing import Any

def take_str(s: str) -> str:
    return s

def main() -> None:
    oa: Any | None = None
    print(take_str(oa))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc_err.returncode == 43


def test_stage141_strict_rejects_list_dict_mismatch() -> None:
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            """
def f(xs: list[float]) -> None:
    return

def main() -> None:
    ys: list[int] = [1, 2]
    f(ys)
""",
            filename="s141_strict.py",
            target="win64",
            compat=False,
        )


def test_stage141_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any

def show(items: list[dict[str, Any]]) -> str:
    return str(items[0]["k"])

def main() -> None:
    raw = [{"k": "ok"}]
    oa: Any | None = "v"
    s: str = oa
    print(show(raw), s)
"""
    py_path = tmp_path / "s141_l64.py"
    out_path = tmp_path / "s141_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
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
