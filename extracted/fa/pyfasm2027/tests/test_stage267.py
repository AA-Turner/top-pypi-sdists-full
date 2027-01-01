"""Stage 267 tests: winsound, wave file I/O + compat wave.open lowering,
shutil.rmtree(ignore_errors=...), subprocess.Popen(stdout/stderr/terminate),
datetime.fromisoformat/replace/diff, bytearray.extend -> list[int],
_lower_single_owner_cb_lambdas default alignment + captured arg annotation,
OptionMenu(*values, command=...), Scrollbar(orient, command), bind_all/unbind_all,
Canvas.itemconfigure, Event.width/height, and reversed() tuple-list bind unrolling.
"""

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
def test_stage267_stdlib_strict_win64(tmp_path: Path) -> None:
    wav_path = tmp_path / "tone.wav"
    missing_dir = tmp_path / "no_such_dir"
    src = f"""
from datetime import datetime, timedelta
import shutil
import wave
import winsound


def main() -> None:
    winsound.PlaySound(None, winsound.SND_PURGE)
    d1: datetime = datetime.fromisoformat("2026-12-27T08:15:30.25")
    d2: datetime = d1.replace(hour=9, minute=45, second=0, microsecond=0)
    delta: timedelta = d2 - d1
    print(d1.hour, d1.minute, d1.microsecond, int(delta.total_seconds()))

    d3: datetime = datetime.fromisoformat("2026-12-28")
    print(d3.year, d3.month, d3.day, d3.hour)

    with wave.open_write_file({str(wav_path)!r}) as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(8000)
        wf.writeframes(b"\\x00\\x00\\x01\\x00\\x02\\x00\\x03\\x00")

    with wave.open_read_file({str(wav_path)!r}) as rf:
        print(rf.getnchannels(), rf.getsampwidth(), rf.getframerate(), rf.getnframes())

    shutil.rmtree({str(missing_dir)!r}, True)
    print(winsound.SND_FILENAME > 0)


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s267_strict", src, compat=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "8 15 250000 5369",
        "2026 12 28 0",
        "1 2 8000 4",
        "True",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage267_compat_main32_patterns_win64(tmp_path: Path) -> None:
    wav_path = tmp_path / "synth.wav"
    src = f"""
import struct
import tkinter as tk
from typing import Callable, Dict, List, Optional
import wave


class Item:
    def __init__(self, tag: str) -> None:
        self.tag = tag


class Switch(tk.Canvas):
    def __init__(
        self,
        parent: tk.Widget,
        initial: bool = True,
        on_toggle: Optional[Callable[[bool], None]] = None,
        on_color: str = "#111111",
        width: int = 50,
        height: int = 28,
    ) -> None:
        super().__init__(parent, width=width, height=height)
        self.state = initial
        self.on_toggle = on_toggle
        self.on_color = on_color
        self.sw_w = width
        self.sw_h = height

    def flip(self) -> None:
        self.state = not self.state
        if self.on_toggle:
            self.on_toggle(self.state)


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.last: str = ""
        self.days_len: int = -1
        self.sw = Switch(
            root,
            initial=False,
            on_toggle=lambda st, it=Item("morning"): self._toggle_item(it, st),
        )
        choices = {{"a": "Alpha", "b": "Beta"}}
        var = tk.StringVar(value="Alpha")
        om = tk.OptionMenu(root, var, *choices.values(), command=self._on_pick)
        om.configure(
            activebackground="#222222",
            activeforeground="#FFFFFF",
            anchor="w",
        )
        cv = tk.Canvas(root, width=120, height=80)
        sb = tk.Scrollbar(root, orient="vertical", command=cv.yview)
        wid = cv.create_rectangle(0, 0, 10, 10)
        ev = tk.Event(width=200, height=100)
        cv.itemconfigure(wid, width=ev.width)
        cv.bind_all("<MouseWheel>", self._on_wheel)
        cv.unbind_all("<MouseWheel>")
        cv.focus_force()
        _s = sb

        quick = [
            ("Once", []),
            ("Week", [0, 1, 2, 3, 4]),
        ]
        for label, days in reversed(quick):
            lbl = tk.Label(root, text=label)
            lbl.bind("<Button-1>", lambda _e, d=days: self._set_days(d))

    def _toggle_item(self, it: Item, enabled: bool) -> None:
        self.last = it.tag + ":" + str(enabled)

    def _on_pick(self, val: str) -> None:
        self.last = val

    def _on_wheel(self, _e: tk.Event) -> None:
        return

    def _set_days(self, days: List[int]) -> None:
        self.days_len = len(days)


def main() -> None:
    buf = bytearray()
    for v in (100, -100, 200):
        buf.extend(struct.pack("<h", v))
    with wave.open({str(wav_path)!r}, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(8000)
        wf.writeframes(bytes(buf))
    with wave.open({str(wav_path)!r}, "rb") as rf:
        nfr = rf.getnframes()
    root = tk.Tk()
    app = App(root)
    app.sw.flip()
    print(
        nfr,
        app.sw.on_color,
        app.sw.sw_w,
        app.sw.sw_h,
        app.last,
    )


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s267_compat", src, compat=True)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "3 #111111 50 28 morning:True",
    ]


def test_stage267_strict_rejects_and_linux64_cross() -> None:
    ba_src = (
        "def main() -> None:\n"
        "    b = bytearray()\n"
        "    b.extend(b'hi')\n"
        "    print(len(b))\n"
    )
    with pytest.raises(CompileTypeError, match="bytearray"):
        compile_to_asm(ba_src, target="win64", sdk_path=SDK_DIR)

    wav_src = (
        "import wave\n"
        "def main() -> None:\n"
        "    with wave.open('x.wav', 'wb') as wf:\n"
        "        wf.setnchannels(1)\n"
    )
    with pytest.raises(CompileTypeError, match="BytesIO"):
        compile_to_asm(wav_src, target="win64", sdk_path=SDK_DIR)

    lin_src = (
        "from datetime import datetime\n"
        "import wave\n"
        "import winsound\n"
        "def main() -> None:\n"
        "    winsound.PlaySound(None, winsound.SND_PURGE)\n"
        "    d = datetime.fromisoformat('2026-12-27T10:20:30')\n"
        "    buf = bytearray()\n"
        "    buf.extend(b'\\x00\\x00')\n"
        "    with wave.open('t.wav', 'wb') as wf:\n"
        "        wf.writeframes(bytes(buf))\n"
        "    print(d.hour, d.minute)\n"
    )
    _ir, res = compile_to_asm(lin_src, target="linux64", sdk_path=SDK_DIR, compat=True)
    assert "format ELF64" in res.asm
    assert "mod_wave__open_write_file" in res.asm
