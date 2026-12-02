from enum import StrEnum


class AdsQualitySegmentsReadingType1State(StrEnum):
    JUDGED = "judged"
    KILLED = "killed"
    NOACTIVATIONSIGNAL = "noActivationSignal"

    def __str__(self) -> str:
        return str(self.value)
