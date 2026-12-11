from enum import StrEnum


class SeoAutopilotEstimateBandBasis(StrEnum):
    DEFAULT = "default"
    MEASURED = "measured"

    def __str__(self) -> str:
        return str(self.value)
