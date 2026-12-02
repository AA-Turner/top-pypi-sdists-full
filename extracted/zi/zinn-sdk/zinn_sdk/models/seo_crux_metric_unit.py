from enum import StrEnum


class SeoCruxMetricUnit(StrEnum):
    MS = "ms"
    SCORE = "score"

    def __str__(self) -> str:
        return str(self.value)
