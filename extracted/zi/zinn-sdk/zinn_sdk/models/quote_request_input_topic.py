from enum import StrEnum


class QuoteRequestInputTopic(StrEnum):
    BILLING = "billing"
    OTHER = "other"
    PARTNERSHIP = "partnership"
    PRESS = "press"
    SALES = "sales"
    SUPPORT = "support"

    def __str__(self) -> str:
        return str(self.value)
