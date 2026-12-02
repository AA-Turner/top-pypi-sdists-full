from enum import StrEnum


class AdsReviewSpecSubject(StrEnum):
    CHANGE = "change"
    EXPERIMENT = "experiment"
    FUNNEL = "funnel"
    QUALITY = "quality"
    RESULTS = "results"

    def __str__(self) -> str:
        return str(self.value)
