"""Stage 280 tests: PEP 484 implicit-Optional parameter widening (`x: T = None`
-> `x: T | None = None`) in `--compat` (fixing `Optional[Any]` with `DYN_NONE`
values passed to `CodeBlockWidget(..., language_hint=lang_hint)`) and fixing
swapped `(text, caption)` argument order in `ctypes.windll.user32.MessageBoxW`
lowering to `_pyfasmc_sdk_msgbox(title, text)`.
"""

from __future__ import annotations

import ast
import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError
from pyfasmc.frontend.parser import parse_and_validate

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage280_implicit_optional_param_from_any_dict_win64(tmp_path: Path) -> None:
    src = """
import json
from typing import Any, Optional


class CodeBox:
    def __init__(self, code: str, language_hint: str = None):
        self.code = code
        self.language_hint = language_hint

    def label(self) -> str:
        return self.language_hint if self.language_hint else "CODE"


def main() -> None:
    blocks: list[dict[str, Any]] = json.loads(
        '[{"code": "a = 1", "language": null}, '
        '{"code": "b = 2"}, '
        '{"code": "c = 3", "language": ""}, '
        '{"code": "d = 4", "language": "lang-python"}]'
    )
    for b in blocks:
        raw_code: str = b.get("code", "")
        lang_hint = b.get("language")
        box = CodeBox(raw_code, language_hint=lang_hint)
        lang_or: str = b.get("language") or "none"
        print(raw_code, "->", box.label(), "|", lang_or)

    plain: Optional[str] = None
    assert plain is None
    print("DEFAULT_OK", CodeBox("d = 4").label())
"""
    entry = tmp_path / "s280_opt.py"
    exe = tmp_path / "s280_opt.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=1,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=15,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "a = 1 -> CODE | none",
        "b = 2 -> CODE | none",
        "c = 3 -> CODE | none",
        "d = 4 -> lang-python | lang-python",
        "DEFAULT_OK CODE",
    ]


def test_stage280_strict_rejects_implicit_optional_param() -> None:
    src = """
def greet(name: str = None) -> str:
    return name if name is not None else "anon"


def main() -> None:
    print(greet())
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(src, filename="s280_strict.py", target="win64", compat=False)


def test_stage280_messageboxw_argument_order_and_linux64() -> None:
    src = """
import ctypes


def show_err(msg: str) -> None:
    ctypes.windll.user32.MessageBoxW(0, msg, "My Title", 0x10)


def main() -> None:
    show_err("Detail text")
"""
    parsed = parse_and_validate(
        src,
        filename="s280_mb.py",
        module_name="s280_mb",
        target="win64",
        compat=True,
    )
    show_fn = next(f for f in parsed.functions if f.name == "show_err")
    mb_calls = [
        nd
        for nd in ast.walk(show_fn)
        if isinstance(nd, ast.Call)
        and isinstance(nd.func, ast.Name)
        and nd.func.id == "_pyfasmc_sdk_msgbox"
    ]
    assert len(mb_calls) == 1
    # `_rt_sdk_message_box(title, text)` expects caption first, body second.
    assert ast.unparse(mb_calls[0].args[0]) == "'My Title'"
    assert ast.unparse(mb_calls[0].args[1]) == "msg"

    # Linux64 cross-compile of implicit-Optional parameter widening.
    l64_src = """
def fmt(tag: str = None) -> str:
    if tag is not None:
        return tag
    return "default"


def main() -> None:
    print(fmt())
    print(fmt("py"))
"""
    _, emit = compile_to_asm(
        l64_src,
        filename="s280_l64.py",
        target="linux64",
        opt_level=1,
        compat=True,
    )
    assert "format ELF64" in emit.asm
