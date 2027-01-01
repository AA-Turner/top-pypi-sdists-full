"""Unit tests for AsmEmitter, SourceMap, FASM error mapping, and SHA-256 cache."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from pyfasmc.backend.emitter import AsmEmitter
from pyfasmc.compiler import build_file
from pyfasmc.driver import FasmDriver, locate_sdk_dir, parse_fasm_error
from pyfasmc.errors import FasmAssemblyError, SourceSpan

SDK_DIR = Path(__file__).resolve().parents[1] / "sdk"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)


def test_emitter_sections_labels_source_map_and_peephole() -> None:
    em = AsmEmitter("demo.py")
    with em.in_section("data"):
        em.data("val", "dq", "1")
    with em.in_section("text"):
        em.label("entry")
        with em.indented(), em.span(SourceSpan(line=12, col=5)):
            em.emit("mov", "rax", "0")
            em.emit("mov", "[rbp - 8]", "rax")
            em.emit("mov", "rax", "[rbp - 8]")
            em.emit("jmp", ".L_next_0")
        lbl = em.make_label("next")
        em.label(lbl)
        with em.indented():
            em.emit("ret")
    res = em.render(peephole=True)
    assert "xor     eax, eax" in res.asm
    assert "jmp" not in res.asm
    assert res.asm.count("mov     rax, [rbp - 8]") == 0
    payload = json.loads(res.source_map.to_json())
    assert payload["python_file"] == "demo.py"
    assert any(v["line"] == 12 for v in payload["mappings"].values())


def test_parse_fasm_error_extracts_line_and_message() -> None:
    raw = (
        "flat assembler  version 1.73.36\n"
        "foo.asm [42]:\n"
        "    bad_op rax\n"
        "error: illegal instruction.\n"
    )
    line, msg = parse_fasm_error(raw)
    assert line == 42
    assert "illegal instruction" in msg


@pytest.mark.skipif(not HAS_FASM, reason="FASM binary not available in sdk/bin")
def test_driver_maps_fasm_error_back_to_python_span(tmp_path: Path) -> None:
    em = AsmEmitter("broken.py")
    with em.in_section("header"):
        em.directive("format PE64 console 5.0")
        em.directive("entry start")
    with em.in_section("text"):
        em.directive("section '.text' code readable executable")
        em.label("start")
        with em.indented(), em.span(SourceSpan(line=7, col=3)):
            em.emit("not_a_real_opcode", "rax")
    res = em.render()
    drv = FasmDriver(sdk_dir=locate_sdk_dir(SDK_DIR), cache_dir=tmp_path / "cache")
    with pytest.raises(FasmAssemblyError) as exc_info:
        drv.assemble(res.asm, tmp_path / "broken.exe", source_map=res.source_map, use_cache=False)
    err = exc_info.value
    assert err.span == SourceSpan(line=7, col=3)
    assert "broken.py:7:3" in str(err)


@pytest.mark.skipif(not HAS_FASM, reason="FASM binary not available in sdk/bin")
def test_build_cache_hit_and_no_cache(tmp_path: Path) -> None:
    target = "win64" if os.name == "nt" else "linux64"
    suffix = ".exe" if os.name == "nt" else ""
    src = tmp_path / "prog.py"
    src.write_text("print(42)\n", encoding="utf-8")
    exe = tmp_path / f"prog{suffix}"
    cache = tmp_path / "cache"

    first = build_file(src, exe, target=target, sdk_path=SDK_DIR, cache_dir=cache, use_cache=True)
    second = build_file(src, exe, target=target, sdk_path=SDK_DIR, cache_dir=cache, use_cache=True)
    third = build_file(src, exe, target=target, sdk_path=SDK_DIR, cache_dir=cache, use_cache=False)

    assert not first.assemble_result.from_cache
    assert second.assemble_result.from_cache
    assert not third.assemble_result.from_cache
