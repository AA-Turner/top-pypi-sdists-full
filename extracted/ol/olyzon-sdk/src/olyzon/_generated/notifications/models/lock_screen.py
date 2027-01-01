from enum import StrEnum


class LockScreen(StrEnum):
    HIDDEN = "hidden"
    SHOWN = "shown"

    def __str__(self) -> str:
        return str(self.value)
