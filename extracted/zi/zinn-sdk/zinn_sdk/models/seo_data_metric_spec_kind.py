from enum import StrEnum


class SeoDataMetricSpecKind(StrEnum):
    COUNT = "count"
    POSITION = "position"
    SCORE = "score"

    def __str__(self) -> str:
        return str(self.value)
