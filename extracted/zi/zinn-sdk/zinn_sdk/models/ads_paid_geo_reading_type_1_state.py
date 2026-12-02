from enum import StrEnum


class AdsPaidGeoReadingType1State(StrEnum):
    JUDGED = "judged"
    NOPAIDSIGNAL = "noPaidSignal"

    def __str__(self) -> str:
        return str(self.value)
