from enum import StrEnum


class SiteCleanerJobTrigger(StrEnum):
    MANUAL = "manual"
    SCHEDULE = "schedule"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
