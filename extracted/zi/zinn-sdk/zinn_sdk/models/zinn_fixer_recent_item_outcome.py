from enum import StrEnum


class ZinnFixerRecentItemOutcome(StrEnum):
    FAILED = "failed"
    FIXED = "fixed"
    PROPOSED = "proposed"
    REFUSED = "refused"
    SKIPPED = "skipped"
    UNPROVEN = "unproven"

    def __str__(self) -> str:
        return str(self.value)
