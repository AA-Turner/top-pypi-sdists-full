"""Leaf `Event` class shared by `tkinter` and `customtkinter` without circular imports."""

from __future__ import annotations


class Event:
    """Lightweight event payload matching common `tkinter.Event` fields."""

    x: int
    y: int
    x_root: int
    y_root: int
    keysym: str
    char: str
    delta: int
    num: int
    state: int
    width: int
    height: int

    def __init__(
        self,
        x: int = 0,
        y: int = 0,
        x_root: int = 0,
        y_root: int = 0,
        keysym: str = "",
        char: str = "",
        delta: int = 0,
        num: int = 0,
        state: int = 0,
        width: int = 0,
        height: int = 0,
    ) -> None:
        self.x = x
        self.y = y
        self.x_root = x_root
        self.y_root = y_root
        self.keysym = keysym
        self.char = char
        self.delta = delta
        self.num = num
        self.state = state
        self.width = width
        self.height = height
