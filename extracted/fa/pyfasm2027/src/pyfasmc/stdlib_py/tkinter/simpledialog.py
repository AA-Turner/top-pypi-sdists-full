"""Pure-FASM `tkinter.simpledialog` with modal Toplevel prompt (headless-guarded)."""

from __future__ import annotations

from _pyfasmc_native import os_getenv, pg_active_hwnd
from customtkinter import (
    _ACTIVE_CTK_ROOTS,
    CTk,
    CTkBaseClass,
    CTkButton,
    CTkCallbackOwner,
    CTkEntry,
    CTkFrame,
    CTkLabel,
)


class _SimplePromptDlg(CTkCallbackOwner):  # type: ignore[misc]
    win: CTkBaseClass
    entry: CTkEntry
    accepted: bool
    result_text: str

    def __init__(self, root: CTk, title: str, prompt: str, initialvalue: str) -> None:
        self.accepted = False
        self.result_text = initialvalue
        self.win = CTkBaseClass(root, "toplevel")
        self.win.window_title = title
        self.win.req_w = 380
        self.win.req_h = 156
        self.win.fg_color = ("#F8FAFC", "#0F172A")
        body: CTkFrame = CTkFrame(self.win, fg_color=("transparent", "transparent"))
        body.pack(padx=(16, 16), pady=(14, 14), fill="both", expand=True, side="top")
        lbl: CTkLabel = CTkLabel(body, prompt, anchor="w", justify="left")
        lbl.pack(padx=(0, 0), pady=(0, 8), fill="x", expand=False, side="top")
        self.entry = CTkEntry(body, height=34, width=320)
        self.entry.entry_text = initialvalue
        self.entry.focused = True
        self.entry.pack(padx=(0, 0), pady=(0, 12), fill="x", expand=False, side="top")
        self.entry.bind_cb("<Return>", 1, "", "", self)
        self.win.bind_cb("<Escape>", 2, "", "", self)
        btns: CTkFrame = CTkFrame(body, fg_color=("transparent", "transparent"))
        btns.pack(padx=(0, 0), pady=(0, 0), fill="x", expand=False, side="bottom")
        ok_b: CTkButton = CTkButton(
            btns,
            "OK",
            1,
            "",
            30,
            86,
            6,
            ("#2563EB", "#3B82F6"),
            ("#1D4ED8", "#2563EB"),
            ("#FFFFFF", "#FFFFFF"),
            ("#2563EB", "#3B82F6"),
            0,
            None,
            self,
        )
        ok_b.pack(padx=(8, 0), pady=(0, 0), fill="none", expand=False, side="right")
        cn_b: CTkButton = CTkButton(
            btns,
            "Cancel",
            2,
            "",
            30,
            86,
            6,
            ("#E2E8F0", "#334155"),
            ("#CBD5E1", "#475569"),
            ("#0F172A", "#F8FAFC"),
            ("#CBD5E1", "#475569"),
            0,
            None,
            self,
        )
        cn_b.pack(padx=(0, 0), pady=(0, 0), fill="none", expand=False, side="right")
        root.wait_window(self.win)

    def _dispatch_cb(self, cb_id: int, arg: str) -> None:
        _a: str = arg
        if cb_id == 1:
            self.accepted = True
            self.result_text = self.entry.get()
            self.win.destroy()
        elif cb_id == 2:
            self.accepted = False
            self.win.destroy()


def askstring(
    title: str = "",
    prompt: str = "",
    initialvalue: str = "",
    parent: CTkBaseClass | None = None,
) -> str | None:
    _p: CTkBaseClass | None = parent
    if (
        os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1"
        or pg_active_hwnd() == 0
        or len(_ACTIVE_CTK_ROOTS) == 0
    ):
        return initialvalue if len(initialvalue) > 0 else None
    root: CTk = _ACTIVE_CTK_ROOTS[len(_ACTIVE_CTK_ROOTS) - 1]
    dlg: _SimplePromptDlg = _SimplePromptDlg(root, title, prompt, initialvalue)
    if not dlg.accepted:
        return None
    return dlg.result_text


def askinteger(
    title: str = "",
    prompt: str = "",
    initialvalue: int = 0,
    parent: CTkBaseClass | None = None,
) -> int | None:
    raw: str | None = askstring(title, prompt, str(initialvalue), parent)
    if raw is None:
        return None
    s: str = raw.strip()
    if len(s) == 0:
        return None
    neg: bool = False
    if s[0] == "-":
        neg = True
        s = s[1:]
    if len(s) == 0 or not s.isdigit():
        return initialvalue
    v: int = int(s)
    return -v if neg else v


def askfloat(
    title: str = "",
    prompt: str = "",
    initialvalue: float = 0.0,
    parent: CTkBaseClass | None = None,
) -> float | None:
    raw: str | None = askstring(title, prompt, str(initialvalue), parent)
    if raw is None:
        return None
    s: str = raw.strip()
    if len(s) == 0:
        return None
    return float(s)
