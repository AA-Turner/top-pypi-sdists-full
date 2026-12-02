from enum import StrEnum


class SiteCapacitySource(StrEnum):
    NONE = "none"
    STAFF = "staff"
    SUBSCRIPTION = "subscription"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
