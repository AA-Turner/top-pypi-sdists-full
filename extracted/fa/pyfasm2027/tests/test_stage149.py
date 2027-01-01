"""Stage 149 tests: compat_infer dict.get, nested dict subscript, Any iter, and DictComp."""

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
def test_stage149_nested_dict_inference_and_dictcomp_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s149_cache",
        """
from typing import Any

class Store:
    def __init__(self) -> None:
        self.results = {"en": [], "ru": []}
        self.cache = {"en": {}, "ru": {}}

    def ingest(self, lang: str, resp: dict[str, Any]) -> None:
        items = resp.get("items", [])
        self.results[lang] = items
        self.cache[lang] = {q.get("id"): q for q in items}

    def add_more(self, lang: str, resp: dict[str, Any]) -> None:
        more = resp.get("items", [])
        for q in more:
            self.cache[lang][q.get("id")] = q

    def lookup(self, lang: str, qid: int) -> str:
        if qid in self.cache[lang]:
            return str(self.cache[lang][qid]["title"])
        return "MISSING"

def main() -> None:
    st = Store()
    st.ingest("en", {"items": [{"id": 1, "title": "alpha"}]})
    st.add_more("en", {"items": [{"id": 2, "title": "beta"}]})
    print(len(st.results["en"]), st.lookup("en", 1), st.lookup("en", 2))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 alpha beta"


def test_stage149_strict_rejects_unannotated_dict_fields() -> None:
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            """
class Store:
    def __init__(self) -> None:
        self.cache = {"en": {}}
""",
            filename="s149_strict.py",
            target="win64",
            compat=False,
        )


def test_stage149_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any

class Cache:
    def __init__(self) -> None:
        self.by_lang = {"en": {}}

    def put(self, lang: str, resp: dict[str, Any]) -> None:
        items = resp.get("items", [])
        for q in items:
            self.by_lang[lang][q.get("id")] = q

def main() -> None:
    c = Cache()
    c.put("en", {"items": [{"id": "k1", "v": 7}]})
    print(str(c.by_lang["en"]["k1"]["v"]))
"""
    py_path = tmp_path / "s149_l64.py"
    out_path = tmp_path / "s149_l64"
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
