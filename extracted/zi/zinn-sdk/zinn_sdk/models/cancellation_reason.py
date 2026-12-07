from enum import StrEnum


class CancellationReason(StrEnum):
    MISSING_FEATURE = "missing_feature"
    MOVING_HOST = "moving_host"
    NO_LONGER_NEEDED = "no_longer_needed"
    OTHER = "other"
    PERFORMANCE = "performance"
    SUPPORT = "support"
    TECHNICAL = "technical"
    TEMPORARY = "temporary"
    TOO_EXPENSIVE = "too_expensive"

    def __str__(self) -> str:
        return str(self.value)
