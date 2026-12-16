from enum import StrEnum


class SyndicationConnectionPagePlanSource(StrEnum):
    FREE = "free"
    HOSTING = "hosting"
    NONE = "none"
    PLAN = "plan"
    STAFF = "staff"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
