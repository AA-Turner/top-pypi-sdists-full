"""Stage 279 tests: `CTkFrame`/`CTkLabel` `<Button-1>` hit-testing and dispatch
with `bind_owner` (plus `<Return>`/`<Escape>` owner dispatch and `compat_gui`
lowering of `self.<method>` bound callbacks in widget subclasses such as
`QuestionCard` and `HeaderBar` — zero HTTP calls).
"""

from __future__ import annotations

import ast
import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.frontend.parser import parse_and_validate

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage279_ctk_card_button1_bind_owner_win64(tmp_path: Path) -> None:
    src = """
import customtkinter as ctk
from customtkinter import _dispatch_bind_b1, _hit_interactive


class Card(ctk.CTkFrame):
    def __init__(self, master, qid, on_click):
        super().__init__(master, fg_color="#1d1f2e")
        self.qid = qid
        self.on_click = on_click
        self.row = ctk.CTkFrame(self, fg_color="transparent")
        self.title_lbl = ctk.CTkLabel(self.row, text="Question")
        self.bind("<Button-1>", self.on_card_click)
        self._bind_child(self.row)

    def _bind_child(self, widget):
        widget.bind("<Button-1>", self.on_card_click, add="+")
        for sub in widget.winfo_children():
            self._bind_child(sub)

    def on_card_click(self, event=None):
        self.on_click(self.qid, self)


class Header(ctk.CTkFrame):
    def __init__(self, master, on_search):
        super().__init__(master, fg_color="transparent")
        self.on_search = on_search
        self.entry = ctk.CTkEntry(self)
        self.entry.bind("<Return>", lambda e: self.trigger_search())

    def trigger_search(self):
        self.on_search(self.entry.get())


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.selected = 0
        self.searched = ""
        self.header = Header(self, on_search=self.handle_search)
        self.card1 = Card(self, qid=101, on_click=lambda qid, c: self.select(qid, c))
        self.card2 = Card(self, qid=202, on_click=lambda qid, c: self.select(qid, c))

    def handle_search(self, text):
        self.searched = text

    def select(self, qid, card):
        self.selected = qid
        print("SELECTED", qid, card.qid)


def main():
    app = App()
    app.abs_x = 0
    app.abs_y = 0
    app.abs_w = 800
    app.abs_h = 600
    app.card1.abs_x = 10
    app.card1.abs_y = 50
    app.card1.abs_w = 300
    app.card1.abs_h = 80
    app.card1.row.abs_x = 20
    app.card1.row.abs_y = 60
    app.card1.row.abs_w = 280
    app.card1.row.abs_h = 40
    app.card1.title_lbl.abs_x = 25
    app.card1.title_lbl.abs_y = 65
    app.card1.title_lbl.abs_w = 200
    app.card1.title_lbl.abs_h = 24
    app.card2.abs_x = 10
    app.card2.abs_y = 150
    app.card2.abs_w = 300
    app.card2.abs_h = 80
    app.card2.row.abs_x = 20
    app.card2.row.abs_y = 160
    app.card2.row.abs_w = 280
    app.card2.row.abs_h = 40
    app.card2.title_lbl.abs_x = 25
    app.card2.title_lbl.abs_y = 165
    app.card2.title_lbl.abs_w = 200
    app.card2.title_lbl.abs_h = 24

    hit_lbl = _hit_interactive(app, 40, 70)
    assert hit_lbl is not None
    print("HIT_LBL_CB_NZ", hit_lbl.bind_button1_cb > 0)
    print("HIT_LBL_OWNER_OK", hit_lbl.bind_owner is app.card1)
    _dispatch_bind_b1(app, hit_lbl, 40, 70)

    hit_frame = _hit_interactive(app, 15, 220)
    assert hit_frame is not None
    print("HIT_FRAME_OWNER_OK", hit_frame.bind_owner is app.card2)
    _dispatch_bind_b1(app, hit_frame, 15, 220)

    app.header.entry.insert(0, "python")
    print("RET_OWNER_OK", app.header.entry.bind_owner is app.header)
    app.header.entry.bind_owner._dispatch_cb(app.header.entry.bind_return_cb, "")
    print("SEARCHED", app.searched)


if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s279_ctk_click.py"
    exe = tmp_path / "s279_ctk_click.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=1,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=15,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "HIT_LBL_CB_NZ True",
        "HIT_LBL_OWNER_OK True",
        "SELECTED 101 101",
        "HIT_FRAME_OWNER_OK True",
        "SELECTED 202 202",
        "RET_OWNER_OK True",
        "SEARCHED python",
    ]


def test_stage279_bind_owner_lowering_preserves_other_events() -> None:
    src = """
import customtkinter as ctk


class Card(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master)
        self.lbl = ctk.CTkLabel(self, text="hi")
        self.bind("<Button-1>", self.on_click)
        self.lbl.bind("<Button-1>", self.on_click, add="+")
        self.bind("<Configure>", self.on_cfg)

    def on_click(self, event=None):
        print("clicked")

    def on_cfg(self, event):
        print(event)
"""
    parsed = parse_and_validate(src, filename="s279_ast.py", module_name="s279_ast", compat=True)
    card_cls = parsed.classes["Card"]
    init_node = card_cls.methods["__init__"][1]
    bind_calls = [
        nd
        for nd in ast.walk(init_node)
        if isinstance(nd, ast.Call)
        and isinstance(nd.func, ast.Attribute)
        and nd.func.attr == "bind_cb"
    ]
    b1_calls = [
        c
        for c in bind_calls
        if c.args and isinstance(c.args[0], ast.Constant) and c.args[0].value == "<Button-1>"
    ]
    assert len(b1_calls) == 2
    for call in b1_calls:
        assert isinstance(call.args[1], ast.Constant)
        assert isinstance(call.args[1].value, int) and call.args[1].value > 0
        assert any(kw.arg == "bind_owner" for kw in call.keywords)

    cfg_calls = [
        c
        for c in bind_calls
        if c.args and isinstance(c.args[0], ast.Constant) and c.args[0].value == "<Configure>"
    ]
    assert len(cfg_calls) == 1
    assert isinstance(cfg_calls[0].args[1], ast.Constant)
    assert isinstance(cfg_calls[0].args[1].value, int) and cfg_calls[0].args[1].value > 0
    assert any(kw.arg == "bind_owner" for kw in cfg_calls[0].keywords)


def test_stage279_win64_asm_and_linux64_rejects_ctk_gdi() -> None:
    from pyfasmc.errors import UnsupportedFeatureError

    src = """
import customtkinter as ctk
from customtkinter import _dispatch_bind_b1, _hit_interactive


def main() -> None:
    root: ctk.CTk = ctk.CTk()
    card: ctk.CTkFrame = ctk.CTkFrame(root)
    card.bind_cb("<Button-1>", 1, "", "", card)
    hit: ctk.CTkBaseClass | None = _hit_interactive(root, 1, 1)
    if hit is not None:
        _dispatch_bind_b1(root, hit, 1, 1)
"""
    _, emit = compile_to_asm(src, filename="s279_w64.py", target="win64", opt_level=1, compat=False)
    assert "format PE64" in emit.asm
    assert "_dispatch_bind_b1" in emit.asm

    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
        compile_to_asm(src, filename="s279_l64.py", target="linux64", opt_level=1, compat=False)
