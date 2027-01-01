"""Pure-FASM `tkinter.filedialog` backed by native Win32 file/folder dialogs."""

from __future__ import annotations

from _pyfasmc_native import dlg_open_file, dlg_pick_folder, os_getenv, pg_active_hwnd


def _is_headless() -> bool:
    return os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1"


def _build_filter(filetypes: list[tuple[str, str]] | None) -> str:
    if filetypes is None or len(filetypes) == 0:
        return ""
    parts: list[str] = []
    for pair in filetypes:
        label: str = pair[0]
        raw_pat: str = pair[1]
        pat: str = raw_pat.replace(" ", ";").strip()
        if len(pat) == 0:
            pat = "*.*"
        parts.append(label + "\t" + pat)
    return "\t".join(parts) + "\t"


def askopenfilename(
    title: str = "",
    initialdir: str = "",
    initialfile: str = "",
    filetypes: list[tuple[str, str]] | None = None,
) -> str:
    if _is_headless():
        return initialfile
    flt: str = _build_filter(filetypes)
    return dlg_open_file(pg_active_hwnd(), title, initialdir, initialfile, flt, False, False, "")


def asksaveasfilename(
    title: str = "",
    initialdir: str = "",
    initialfile: str = "",
    defaultextension: str = "",
    filetypes: list[tuple[str, str]] | None = None,
) -> str:
    if _is_headless():
        if len(initialfile) > 0 and len(defaultextension) > 0 and not initialfile.endswith(
            defaultextension
        ):
            return initialfile + defaultextension
        return initialfile
    ext: str = defaultextension
    if len(ext) > 0 and ext[0] == ".":
        ext = ext[1:]
    flt: str = _build_filter(filetypes)
    chosen: str = dlg_open_file(
        pg_active_hwnd(), title, initialdir, initialfile, flt, False, True, ext
    )
    if len(chosen) > 0 and len(defaultextension) > 0:
        low_c: str = chosen.lower()
        low_e: str = defaultextension.lower()
        last_sep: int = max(low_c.rfind("/"), low_c.rfind("\\"))
        if not low_c.endswith(low_e) and low_c.rfind(".") < last_sep:
            return chosen + defaultextension
    return chosen


def askdirectory(title: str = "", initialdir: str = "") -> str:
    if _is_headless():
        return initialdir
    return dlg_pick_folder(pg_active_hwnd(), title, initialdir)


def askopenfilenames(
    title: str = "",
    initialdir: str = "",
    filetypes: list[tuple[str, str]] | None = None,
) -> list[str]:
    if _is_headless():
        return []
    flt: str = _build_filter(filetypes)
    raw: str = dlg_open_file(pg_active_hwnd(), title, initialdir, "", flt, True, False, "")
    if len(raw) == 0:
        return []
    out: list[str] = []
    for item in raw.split("\n"):
        if len(item) > 0:
            out.append(item)
    return out
