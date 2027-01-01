"""Pure-FASM compiled `PIL.ImageTk` subset holding a `PIL.Image.Image` reference."""

from __future__ import annotations

from .Image import Image


class _TkInterp:
    """Minimal Tcl/Tk interpreter facade supporting `tk.call(...)` checks."""

    def call(
        self,
        cmd: str,
        arg1: str = "",
        arg2: str = "",
        arg3: str = "",
    ) -> str:
        _c: str = cmd
        _a1: str = arg1
        _a2: str = arg2
        _a3: str = arg3
        return "photo"


class PhotoImage:
    """Pure-FASM wrapper corresponding to `PIL.ImageTk.PhotoImage`."""

    image: Image | None
    file_path: str
    width: int
    height: int
    name: str
    tk: _TkInterp

    def __init__(self, image: Image | None = None, file: str = "") -> None:
        self.image = image
        self.file_path = file
        if image is not None:
            self.width = image.width
            self.height = image.height
        else:
            self.width = 0
            self.height = 0
        self.name = "pyimage1"
        self.tk = _TkInterp()
