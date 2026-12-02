from enum import StrEnum


class AdsGrowPlanCalendarItemKind(StrEnum):
    COPY_REFRESH = "copy_refresh"
    PEAK = "peak"
    REVIEW = "review"
    STRUCTURE_REVIEW = "structure_review"

    def __str__(self) -> str:
        return str(self.value)
