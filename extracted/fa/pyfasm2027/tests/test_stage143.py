"""Stage 143 tests: recursive Any/JsonValue -> container coercion & json.dump(s) Any helper."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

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
def test_stage143_json_nested_dict_load_and_dump_win64(tmp_path: Path) -> None:
    out_json = (tmp_path / "roundtrip.json").as_posix()
    proc = _build_and_run(
        tmp_path,
        "s143_json",
        f"""
import json
from typing import Any

def load_map(raw: str) -> dict[str, dict[str, Any]]:
    data = json.loads(raw)
    if isinstance(data, dict):
        return data
    return {{}}

def main() -> None:
    raw = '{{"q1": {{"title": "Hi", "score": 5, "ok": true, "tags": ["py", "asm"], "meta": null}}}}'
    m = load_map(raw)
    s = json.dumps(m)
    with open("{out_json}", "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2, ensure_ascii=False)
    with open("{out_json}", "r", encoding="utf-8") as rf:
        loaded = json.load(rf)
    m2: dict[str, dict[str, Any]] = loaded
    any_d: dict[str, int] = {{"x": 10, "y": 20}}
    a: Any = any_d
    nums: list[int] = json.loads("[1, 2, 3]")
    print(m["q1"]["title"], m["q1"]["score"], m2["q1"]["ok"], nums[2], json.dumps(a))
    print(s)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == 'Hi 5 True 3 {"x": 10, "y": 20}'
    assert '"q1": {' in lines[1]
    assert '"title": "Hi"' in lines[1]
    assert '"score": 5' in lines[1]
    assert '"ok": true' in lines[1]
    assert '"tags": ["py", "asm"]' in lines[1]
    assert '"meta": null' in lines[1]
    assert Path(out_json).read_text(encoding="utf-8") == lines[1]

    proc_bad = _build_and_run(
        tmp_path,
        "s143_bad",
        """
import json
from typing import Any

def main() -> None:
    bad: dict[str, dict[str, Any]] = json.loads('{"q1": 42}')
    print(len(bad))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc_bad.returncode == 43


def test_stage143_strict_rejects_nested_json_dump_and_any() -> None:
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            """
import json

def main() -> None:
    d: dict[str, dict[str, int]] = {"a": {"b": 1}}
    print(json.dumps(d))
""",
            filename="s143_strict_dump.py",
            target="win64",
            compat=False,
        )
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
from typing import Any

def f(x: Any) -> dict[str, dict[str, int]]:
    return x
""",
            filename="s143_strict_any.py",
            target="win64",
            compat=False,
        )


def test_stage143_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import json
from typing import Any

def main() -> None:
    m: dict[str, dict[str, Any]] = json.loads('{"k": {"v": 7}}')
    a: Any = {"n": 3}
    print(json.dumps(m), json.dumps(a))
"""
    py_path = tmp_path / "s143_l64.py"
    out_path = tmp_path / "s143_l64"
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
