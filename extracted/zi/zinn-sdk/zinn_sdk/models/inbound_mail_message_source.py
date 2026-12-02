from enum import StrEnum


class InboundMailMessageSource(StrEnum):
    RECONCILE = "reconcile"
    WEBHOOK = "webhook"

    def __str__(self) -> str:
        return str(self.value)
