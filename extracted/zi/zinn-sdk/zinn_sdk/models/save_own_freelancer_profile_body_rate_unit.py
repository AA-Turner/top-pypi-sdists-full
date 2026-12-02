from enum import StrEnum


class SaveOwnFreelancerProfileBodyRateUnit(StrEnum):
    DAY = "day"
    HOUR = "hour"
    PROJECT = "project"

    def __str__(self) -> str:
        return str(self.value)
