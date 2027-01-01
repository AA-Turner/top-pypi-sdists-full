"""Pure-FASM compiled `ttkbootstrap` facade backed by `tkinter.ttk` / `customtkinter`."""

from __future__ import annotations

from tkinter import Tk
from tkinter.ttk import (
    Button,
    Checkbutton,
    Combobox,
    Entry,
    Frame,
    Label,
    LabelFrame,
    Labelframe,
    Menubutton,
    Notebook,
    Panedwindow,
    Progressbar,
    Radiobutton,
    Scrollbar,
    Separator,
    Spinbox,
    Style,
    Treeview,
)

from . import constants as constants


class Window(Tk):
    """Themed root window backed by pure-FASM `tkinter.Tk` / `customtkinter.CTk`."""

    themename: str
    style: Style

    def __init__(self, themename: str = "darkly", title: str = "App") -> None:
        super().__init__()
        self.themename = themename
        self.style = Style()
        if len(themename) > 0:
            self.style.theme_use(themename)
        if len(title) > 0:
            self.title(title)


__all__ = [
    "Button",
    "Checkbutton",
    "Combobox",
    "Entry",
    "Frame",
    "Label",
    "LabelFrame",
    "Labelframe",
    "Menubutton",
    "Notebook",
    "Panedwindow",
    "Progressbar",
    "Radiobutton",
    "Scrollbar",
    "Separator",
    "Spinbox",
    "Style",
    "Treeview",
    "Window",
    "constants",
]
