"""Stage 266 tests: multi-owner command widgets with captured/const lambdas,
Canvas cursor/dash/create_line_pts/create_arc, grid uniform, after() wrapper inlining,
random.choices(range(n))/generic random.shuffle, inconsistent dict annotation relaxation,
and _CompatRec_L_ loop-variable subscript rewriting.
"""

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
def test_stage266_compat_main26_patterns_win64(tmp_path: Path) -> None:
    src = """
import random
import tkinter as tk
from typing import Callable, Dict, List, Optional


class MiniBtn(tk.Canvas):
    def __init__(self, parent: tk.Widget, text: str, command: Optional[Callable[[], None]] = None):
        super().__init__(parent, width=80, height=30, cursor="hand2")
        self._text = text
        self._command = command

    def click(self) -> None:
        if self._command:
            self._command()


class Controller:
    def __init__(self) -> None:
        self.log: List[str] = []

    def navigate(self, route: str) -> None:
        self.log.append("nav:" + route)

    def ping(self) -> None:
        self.log.append("ping")


class PanelA(tk.Frame):
    def __init__(self, parent: tk.Widget, app: Controller) -> None:
        super().__init__(parent)
        self.app = app
        self._after_ids: List[str] = []
        self.particles: List[Dict[str, float]] = []
        self.b1 = MiniBtn(self, "Go", command=lambda r="slots": self.app.navigate(r))
        self.b2 = MiniBtn(self, "Ping", command=self.app.ping)
        self.grid_columnconfigure(0, weight=1, uniform="g")

    def schedule(self, ms: int, func: Callable[[], None]) -> str:
        job_id = self.after(ms, func)
        self._after_ids.append(job_id)
        return job_id

    def tick(self) -> None:
        self.schedule(10, self.app.ping)

    def spawn_and_step(self) -> None:
        colors = ["#FFD700", "#00FFAA"]
        self.particles.append(
            {
                "x": random.uniform(1.0, 2.0),
                "vx": 3.5,
                "color": random.choice(colors),
                "life": random.randint(2, 4),
            }
        )
        alive = []
        for p in self.particles:
            p["x"] += p["vx"]
            p["life"] -= 1
            if p["life"] > 0:
                alive.append(p)
        self.particles = alive

    def head_x(self) -> float:
        return self.particles[0]["x"]

    def head_color(self) -> str:
        return self.particles[0]["color"]


class PanelB(tk.Frame):
    def __init__(self, parent: tk.Widget, app: Controller) -> None:
        super().__init__(parent)
        self.app = app
        self.delta = 0
        self.b3 = MiniBtn(self, "Inc", command=lambda: self.adjust(5))
        self.b4 = MiniBtn(self, "Dec", command=lambda: self.adjust(-2))

    def adjust(self, step: int) -> None:
        self.delta += step


def main() -> None:
    random.seed(42)
    root = tk.Tk()
    ctrl = Controller()
    pa = PanelA(root, ctrl)
    pb = PanelB(root, ctrl)
    pa.b1.click()
    pa.b2.click()
    pb.b3.click()
    pb.b4.click()
    pa.tick()
    pa.spawn_and_step()
    c = tk.Canvas(root, width=100, height=100, cursor="cross")
    c.create_line(0, 0, 50, 50, fill="#fff", dash=(3, 5))
    c.create_line([0.0, 0.0, 10.0, 20.0], fill="#0ff", width=2.0, smooth=True)
    c.create_arc(10, 10, 90, 90, start=0, extent=90, fill="#f00", outline="#000", width=1)
    picks = random.choices(range(3), weights=[0, 10, 0], k=1)
    deck = [(1, "A"), (2, "B"), (3, "C"), (4, "D")]
    random.shuffle(deck)
    print(
        ",".join(ctrl.log),
        pb.delta,
        len(pa._after_ids),
        len(pa.particles),
        pa.head_x() > 4.0,
        pa.head_color().startswith("#"),
        picks[0],
        len(deck),
        len(c.items),
    )


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s266_compat", src, compat=True)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "nav:slots,ping 3 1 1 True True 1 4 3",
    ]


def test_stage266_strict_rejects_and_linux64_cross() -> None:
    lam_src = (
        "def main() -> None:\n"
        "    f = lambda x=1: x + 1\n"
        "    print(f())\n"
    )
    with pytest.raises(UnsupportedFeatureError, match="Lambda"):
        compile_to_asm(lam_src, target="win64", sdk_path=SDK_DIR)

    bad_dict_src = (
        "def main() -> None:\n"
        "    d: dict[str, float] = {'x': 1.0, 'c': '#fff'}\n"
        "    print(len(d))\n"
    )
    with pytest.raises(CompileTypeError, match="Expected 'float', got 'str'"):
        compile_to_asm(bad_dict_src, target="win64", sdk_path=SDK_DIR)

    lin_src = (
        "import random\n"
        "def main() -> None:\n"
        "    random.seed(1)\n"
        "    p = random.choices(range(3), weights=[1, 2, 1], k=1)\n"
        "    cards = [(1, 'a'), (2, 'b'), (3, 'c')]\n"
        "    random.shuffle(cards)\n"
        "    print(p[0], len(cards))\n"
    )
    _ir, res = compile_to_asm(lin_src, target="linux64", sdk_path=SDK_DIR, compat=True)
    assert "format ELF64" in res.asm
    assert "_pyfasm_choices_int" in res.asm
