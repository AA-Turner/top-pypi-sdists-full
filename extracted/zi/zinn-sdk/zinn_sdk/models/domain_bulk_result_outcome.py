from enum import StrEnum


class DomainBulkResultOutcome(StrEnum):
    APPLIED = "applied"
    ELSEWHERE = "elsewhere"
    NO_CHANGE = "no_change"
    REFUSED = "refused"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
