"""Stage 74 tests: `--compat` rewrite of local heterogeneous `payload = {...}` for `json.dump`."""

from __future__ import annotations

import json as py_json
import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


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
def test_stage74_local_json_dump_payload_compat_win64(tmp_path: Path) -> None:
    out_file = tmp_path / "save.json"
    escaped_out = str(out_file).replace("\\", "\\\\")
    src = f"""
import json

class SaveMgr:
    def __init__(self, path: str) -> None:
        self.path = path
        self.completed: dict[str, float] = {{"0": 12.5}}
        self.muted: bool = True

    def save(self) -> None:
        try:
            payload = {{
                "completed": self.completed,
                "muted": self.muted,
                "label": "hi",
            }}
            self.muted = False
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

def main() -> None:
    m = SaveMgr("{escaped_out}")
    m.save()
    print(m.muted)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s74_payload", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "False"
    data = py_json.loads(out_file.read_text(encoding="utf-8"))
    assert data == {"completed": {"0": 12.5}, "muted": True, "label": "hi"}


def test_stage74_local_json_dump_payload_linux64_asm() -> None:
    src = """
import json

def save(path: str, scores: dict[str, float], muted: bool) -> None:
    payload = {"scores": scores, "muted": muted}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

def main() -> None:
    save("/tmp/x.json", {"a": 1.5}, False)
"""
    _, emit_res = compile_to_asm(
        src, filename="s74_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=True
    )
    assert "format ELF64" in emit_res.asm
