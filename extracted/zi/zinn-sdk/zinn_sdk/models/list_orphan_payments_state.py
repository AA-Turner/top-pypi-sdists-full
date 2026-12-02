from enum import StrEnum


class ListOrphanPaymentsState(StrEnum):
    ALL = "all"
    IGNORED = "ignored"
    LINKED = "linked"
    OPEN = "open"
    REFUNDED = "refunded"

    def __str__(self) -> str:
        return str(self.value)
