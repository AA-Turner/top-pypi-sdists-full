"""Pure-FASM compiled `tkinter.font` facade."""

from __future__ import annotations

from customtkinter import CTkBaseClass, CTkFont


class Font(CTkFont):  # type: ignore[misc]
    """Font descriptor matching common `tkinter.font.Font` fields and methods."""

    def __init__(
        self,
        family: str = "Segoe UI",
        size: int = 10,
        weight: str = "normal",
        slant: str = "roman",
        root: CTkBaseClass | None = None,
    ) -> None:
        _r: CTkBaseClass | None = root
        super().__init__(size, weight, family, slant)

    def measure(self, text: str) -> int:
        sz: int = -self.size if self.size < 0 else self.size
        cw: int = (sz * 6) // 10
        if cw < 1:
            cw = 1
        return len(text) * cw

    def actual(self) -> dict[str, str]:
        return {
            "family": self.family,
            "size": str(self.size),
            "weight": self.weight,
            "slant": self.slant,
        }


def nametofont(name: str) -> Font:
    return Font(name, 10)


def families() -> list[str]:
    return ["Segoe UI", "Arial", "Consolas", "Times New Roman", "Courier New"]
