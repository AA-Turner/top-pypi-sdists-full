from enum import StrEnum


class OrphanPaymentState(StrEnum):
    IGNORED = "ignored"
    LINKED = "linked"
    OPEN = "open"
    REFUNDED = "refunded"

    def __str__(self) -> str:
        return str(self.value)
