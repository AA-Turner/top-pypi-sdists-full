from enum import StrEnum


class PartnerSeoPlanStatus(StrEnum):
    ACTIVE = "active"
    CANCELLED = "cancelled"
    ENDED = "ended"
    LAPSED = "lapsed"

    def __str__(self) -> str:
        return str(self.value)
