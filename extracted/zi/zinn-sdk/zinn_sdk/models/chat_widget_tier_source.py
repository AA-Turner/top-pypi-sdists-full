from enum import StrEnum


class ChatWidgetTierSource(StrEnum):
    FREE = "free"
    PURCHASE = "purchase"

    def __str__(self) -> str:
        return str(self.value)
