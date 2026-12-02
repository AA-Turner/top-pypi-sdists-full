from enum import StrEnum


class ConnectedServerMode(StrEnum):
    PANEL = "panel"
    WATCH = "watch"

    def __str__(self) -> str:
        return str(self.value)
