"""Stage 170 tests: top-level fn dispatch dicts & single-site captured nested dialog cbs."""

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
def test_stage170_top_fn_dict_and_captured_dialog_cbs_win64(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Canvas:
    def __init__(self) -> None:
        self.acc: int = 0

def _draw_a(c: Canvas, s: int) -> None:
    c.acc += s

def _draw_b(c: Canvas, s: int) -> None:
    c.acc += s * 2

def _draw_def(c: Canvas, s: int) -> None:
    c.acc += s * 10

REGISTRY: dict[str, Callable[[Canvas, int], None]] = {
    "a": _draw_a,
    "b": _draw_b,
}

def _run_draw(draw_fn: Callable[[Canvas, int], None], c: Canvas, s: int) -> None:
    draw_fn(c, s)

def render(name: str, s: int) -> int:
    c = Canvas()
    draw_fn = REGISTRY.get(name, _draw_def)
    _run_draw(draw_fn, c, s)
    return c.acc

class Store:
    def __init__(self) -> None:
        self.notes: dict[str, str] = {}

class CommentDlg:
    def __init__(
        self,
        on_save: Callable[[str], None],
        on_delete: Callable[[], None] | None = None,
    ) -> None:
        self._on_save = on_save
        self._on_delete = on_delete

    def save(self, txt: str) -> None:
        self._on_save(txt)

    def delete(self) -> None:
        if self._on_delete:
            self._on_delete()

class App:
    def __init__(self) -> None:
        self.store = Store()
        self.mods: int = 0

    def edit(self, key: str) -> CommentDlg:
        st = self.store

        def on_save(txt: str):
            st.notes[key] = txt
            self.mods += 1

        def on_del():
            if key in st.notes:
                del st.notes[key]
                self.mods += 1

        return CommentDlg(on_save=on_save, on_delete=on_del)

def main() -> None:
    app = App()
    dlg = app.edit("A1")
    dlg.save("hi")
    saved = app.store.notes["A1"]
    dlg.delete()
    rem = 1 if "A1" in app.store.notes else 0
    print(render("b", 3), render("miss", 2), saved, rem, app.mods)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s170_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "6 20 hi 0 2"


def test_stage170_strict_rejects_top_fn_dict() -> None:
    src = """
from typing import Callable

def _a(x: int) -> None:
    _v: int = x

REG: dict[str, Callable[[int], None]] = {"a": _a}

def main() -> None:
    f = REG.get("a", _a)
    f(1)
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_top_dict.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage170_linux64_cross_compile_top_fn_dict(tmp_path: Path) -> None:
    src = """
from typing import Callable

def _add(out: list[int], v: int) -> None:
    out.append(v)

def _mul(out: list[int], v: int) -> None:
    out.append(v * 3)

REG: dict[str, Callable[[list[int], int], None]] = {
    "add": _add,
    "mul": _mul,
}

def _apply(fn: Callable[[list[int], int], None], out: list[int], v: int) -> None:
    fn(out, v)

def main() -> None:
    out: list[int] = []
    fn = REG.get("mul", _add)
    _apply(fn, out, 4)
    print(out[0])

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s170_linux.py"
    elf = tmp_path / "s170_linux.elf"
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
