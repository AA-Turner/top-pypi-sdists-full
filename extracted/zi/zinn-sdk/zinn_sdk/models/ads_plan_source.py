from enum import StrEnum


class AdsPlanSource(StrEnum):
    NONE = "none"
    PLAN = "plan"
    STAFF = "staff"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
