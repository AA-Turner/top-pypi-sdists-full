from enum import StrEnum


class SeoCruxOverallType2Type1(StrEnum):
    GOOD = "good"
    NEEDS_IMPROVEMENT = "needs_improvement"
    POOR = "poor"

    def __str__(self) -> str:
        return str(self.value)
