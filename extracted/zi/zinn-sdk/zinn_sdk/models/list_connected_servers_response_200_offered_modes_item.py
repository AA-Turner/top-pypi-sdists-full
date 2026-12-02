from enum import StrEnum


class ListConnectedServersResponse200OfferedModesItem(StrEnum):
    PANEL = "panel"
    WATCH = "watch"

    def __str__(self) -> str:
        return str(self.value)
