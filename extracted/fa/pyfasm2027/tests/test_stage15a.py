"""Stage 15a tests: compile-time typed json.dumps/json.dump dispatch (zero Any)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import CompileTypeError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _has_wsl() -> bool:
    if os.name != "nt" or shutil.which("wsl") is None:
        return False
    try:
        r = subprocess.run(
            ["wsl", "--", "sh", "-c", "true"],
            capture_output=True,
            timeout=5,
            check=False,
        )
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


HAS_WSL = _has_wsl()


def _win_to_wsl(path: Path) -> str:
    posix = path.resolve().as_posix()
    drive, rest = posix.split(":", 1)
    return f"/mnt/{drive.lower()}{rest}"


def _build_and_run_win64(
    tmp_path: Path, name: str, src: str
) -> tuple[subprocess.CompletedProcess[str], str]:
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
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return proc, res.emit_result.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_json_dumps_and_dump_typed_dispatch(tmp_path: Path) -> None:
    save_path = tmp_path / "score.json"
    src = f"""
import json

def save_score(path: str, score: int) -> None:
    with open(path, "w", encoding="utf-8") as fw:
        json.dump({{"high_score": score}}, fw)

def main() -> None:
    # bool MUST dispatch to dumps_bool, not dumps_int.
    print(json.dumps(True), json.dumps(False), json.dumps(1), json.dumps(-42))
    print(json.dumps('hi\\n"x"'))
    print(json.dumps(["a", "b"]))
    print(json.dumps([1, 2, 3]))
    empty_i: dict[str, int] = {{}}
    empty_s: dict[str, str] = {{}}
    print(json.dumps(empty_i), json.dumps(empty_s))
    print(json.dumps({{"k": "v"}}))
    print(json.dumps({{"ok": True, "no": False}}))
    save_score({str(save_path)!r}, 9001)
    with open({str(save_path)!r}, "r", encoding="utf-8") as fr:
        data: json.JsonValue = json.load(fr)
        print(data["high_score"].as_int())

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s15a", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "true false 1 -42\n"
        '"hi\\n\\"x\\""\n'
        '["a", "b"]\n'
        "[1, 2, 3]\n"
        "{} {}\n"
        '{"k": "v"}\n'
        '{"ok": true, "no": false}\n'
        "9001\n"
    )


def test_json_dump_rejects_unsupported_types_and_bad_file() -> None:
    with pytest.raises(CompileTypeError, match="does not support type 'set\\[int\\]'"):
        compile_to_asm("import json\nprint(json.dumps({1, 2}))\n", sdk_path=SDK_DIR)
    with pytest.raises(CompileTypeError, match="does not support type 'dict\\[int, str\\]'"):
        compile_to_asm("import json\nd: dict[int, str] = {1: 'a'}\nprint(json.dumps(d))\n")
    with pytest.raises(CompileTypeError, match="expects a text file"):
        compile_to_asm(
            "import json\njson.dump({'a': 1}, 123)\n",
            sdk_path=SDK_DIR,
        )


def test_json_dump_tree_shaking() -> None:
    _, res = compile_to_asm(
        "import json\nprint(json.loads('{\"a\": 1}')['a'].as_int())\n",
        filename="loads_only.py",
        target="win64",
        sdk_path=SDK_DIR,
    )
    assert "mod_json__dumps_dict_str_bool" not in res.asm
    assert "mod_json__dumps_list_int" not in res.asm


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage15a_json_dump_elf(tmp_path: Path) -> None:
    src = (
        "import json\n"
        "def main() -> None:\n"
        "    print(json.dumps(True), json.dumps({'high_score': 7}))\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    )
    _, emit_res = compile_to_asm(
        src, filename="stage15a.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage15a_elf", source_map=emit_res.source_map, use_cache=False
    )
    data = res.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2

    if HAS_WSL:
        wsl_bin = _win_to_wsl(res.output_path)
        proc = subprocess.run(
            ["wsl", "--", "sh", "-c", f"chmod +x '{wsl_bin}' && '{wsl_bin}'"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout == 'true {"high_score": 7}\n'
