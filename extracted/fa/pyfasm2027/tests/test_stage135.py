"""Stage 135 tests: single-owner constructor callback lambda lowering."""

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
def test_stage135_single_owner_cb_lambdas_win64(tmp_path: Path) -> None:
    (tmp_path / "card_mod.py").write_text(
        """
from typing import Callable

class Card:
    def __init__(self, item_id: int, on_click: Callable[[int, "Card"], None]) -> None:
        self.item_id: int = item_id
        self.on_click = on_click

    def trigger(self) -> None:
        if self.on_click:
            self.on_click(self.item_id, self)
""",
        encoding="utf-8",
    )
    proc = _build_and_run(
        tmp_path,
        "s135_cb",
        """
from card_mod import Card

class App:
    def __init__(self) -> None:
        self.events: list[str] = []

    def handle(self, item_id: int, lang: str, card: Card) -> None:
        self.events.append(f"{lang}:{item_id}:{card.item_id}")

    def run(self) -> str:
        langs: list[str] = ["EN", "RU"]
        cards: list[Card] = []
        idx: int = 10
        for lg in langs:
            c = Card(idx, on_click=lambda q_id, cd, l=lg: self.handle(q_id, l, cd))
            cards.append(c)
            idx += 5
        c_pos = Card(99, lambda q_id, cd, l="DE": self.handle(q_id, l, cd))
        cards.append(c_pos)
        for c in cards:
            c.trigger()
        return "|".join(self.events)

def main() -> None:
    print(App().run())

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "EN:10:10|RU:15:15|DE:99:99"


def test_stage135_strict_still_rejects_lambda() -> None:
    with pytest.raises(UnsupportedFeatureError, match="Lambda"):
        compile_to_asm(
            """
def main() -> None:
    print(lambda q_id, cd, l="EN": q_id)
""",
            filename="s135_strict.py",
            target="win64",
            compat=False,
        )


def test_stage135_linux64_cross_compile(tmp_path: Path) -> None:
    (tmp_path / "l64_btn.py").write_text(
        """
class Btn:
    def __init__(self, bid: int, cb) -> None:
        self.bid: int = bid
        self.cb = cb

    def fire(self) -> None:
        if self.cb:
            self.cb(self.bid, self)
""",
        encoding="utf-8",
    )
    src = """
from l64_btn import Btn

class Host:
    def __init__(self) -> None:
        self.total: int = 0

    def hit(self, bid: int, tag: str, btn: Btn) -> None:
        self.total = self.total + bid + len(tag) + btn.bid

    def go(self) -> int:
        t: str = "ok"
        b = Btn(7, cb=lambda i, bt, s=t: self.hit(i, s, bt))
        b.fire()
        return self.total

def main() -> None:
    print(Host().go())
"""
    py_path = tmp_path / "s135_l64.py"
    out_path = tmp_path / "s135_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "mod_l64_btn__Btn" in emit_res.asm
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
