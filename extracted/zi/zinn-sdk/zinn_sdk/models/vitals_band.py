from enum import StrEnum


class VitalsBand(StrEnum):
    GOOD = "good"
    NEEDS_IMPROVEMENT = "needs_improvement"
    POOR = "poor"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
