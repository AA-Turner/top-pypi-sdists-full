from enum import StrEnum


class Frontend(StrEnum):
    DESKTOP = "desktop"
    MOBILE = "mobile"
    TUI = "tui"
    WEB = "web"

    def __str__(self) -> str:
        return str(self.value)
