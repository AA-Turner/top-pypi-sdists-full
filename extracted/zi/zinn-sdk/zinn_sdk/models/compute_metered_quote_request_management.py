from enum import StrEnum


class ComputeMeteredQuoteRequestManagement(StrEnum):
    BARE = "bare"
    PANEL = "panel"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
