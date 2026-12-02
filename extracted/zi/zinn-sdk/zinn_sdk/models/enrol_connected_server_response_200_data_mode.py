from enum import StrEnum


class EnrolConnectedServerResponse200DataMode(StrEnum):
    PANEL = "panel"
    WATCH = "watch"

    def __str__(self) -> str:
        return str(self.value)
