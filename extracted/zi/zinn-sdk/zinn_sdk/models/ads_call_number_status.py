from enum import StrEnum


class AdsCallNumberStatus(StrEnum):
    ACTIVE = "active"
    FAILED = "failed"
    HELD = "held"
    ORDERING = "ordering"
    RELEASED = "released"
    RELEASING = "releasing"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
