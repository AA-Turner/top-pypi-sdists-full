from enum import StrEnum


class AdsPlacementGoalReportType0Verdict(StrEnum):
    NO_DATA = "no_data"
    OFF_TARGET = "off_target"
    ON_TARGET = "on_target"

    def __str__(self) -> str:
        return str(self.value)
