from enum import StrEnum


class AiCreditHistoryLineKind(StrEnum):
    GRANT = "grant"
    PURCHASE = "purchase"
    REFUND = "refund"
    SPEND = "spend"

    def __str__(self) -> str:
        return str(self.value)
