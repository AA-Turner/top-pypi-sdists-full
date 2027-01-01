"""Stage 193 tests: tuple-keyed dict comprehension & compat empty dict inference."""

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
    entry = tmp_path / f"{name}.py"
    exe = tmp_path / f"{name}.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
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
def test_stage193_empty_dict_infer_and_tuple_key_comp_win64(tmp_path: Path) -> None:
    src = """
class Store:
    def __init__(self) -> None:
        self._data: dict[str, dict[tuple[int, int], str]] = {
            "S1": {(0, 0): "=A1", (1, 0): "=B1", (1, 2): "=C2"}
        }

    def delete_row(self, sheet: str, row_idx: int) -> None:
        to_del = [k for k in self._data[sheet] if k[0] == row_idx]
        for k in to_del:
            del self._data[sheet][k]
        new_dict = {}
        for (r, c), f in self._data[sheet].items():
            if r > row_idx:
                new_dict[(r - 1, c)] = f
            else:
                new_dict[(r, c)] = f
        self._data[sheet] = new_dict

def main() -> None:
    b_els: dict[str, str | None] = {"top": "single", "bottom": None}
    vis = {}
    for k, el in b_els.items():
        if el is not None:
            v = el.lower()
            vis[k] = bool(v and v != "none")
        else:
            vis[k] = False
    st = Store()
    st.delete_row("S1", 0)
    print(
        1 if vis["top"] else 0,
        1 if vis["bottom"] else 0,
        len(st._data["S1"]),
        st._data["S1"][(0, 0)],
        st._data["S1"][(0, 2)],
    )

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s193_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 0 2 =B1 =C2"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage193_strict_tuple_key_comp_and_reject_empty_dict(tmp_path: Path) -> None:
    ok_src = """
def main() -> None:
    m: dict[tuple[int, int], str] = {(0, 1): "a", (1, 0): "b", (1, 2): "c"}
    hits: list[tuple[int, int]] = [k for k in m if k[0] == 1]
    print(len(hits))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s193_strict", ok_src, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2"

    bad_src = """
def main() -> None:
    vis = {}
    vis["top"] = True
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            bad_src,
            filename="strict_empty_dict.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage193_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    m: dict[tuple[int, int], str] = {(0, 0): "x", (2, 1): "y"}
    ks: list[tuple[int, int]] = [k for k in m if k[0] == 2]
    b: dict[str, str | None] = {"a": "ok", "b": None}
    vis = {}
    for k, el in b.items():
        if el is not None:
            vis[k] = True
        else:
            vis[k] = False
    print(len(ks), 1 if vis["a"] else 0)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s193_linux.py"
    elf = tmp_path / "s193_linux.elf"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        elf,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    assert res.assemble_result.output_path.is_file()
    assert res.assemble_result.output_path.stat().st_size > 0
