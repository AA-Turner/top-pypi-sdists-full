from enum import StrEnum


class SupportGuardEventAction(StrEnum):
    HELD = "held"
    MERGED = "merged"
    REFUSED = "refused"

    def __str__(self) -> str:
        return str(self.value)
