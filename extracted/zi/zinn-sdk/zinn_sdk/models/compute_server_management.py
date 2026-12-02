from enum import StrEnum


class ComputeServerManagement(StrEnum):
    BARE = "bare"
    PANEL = "panel"

    def __str__(self) -> str:
        return str(self.value)
