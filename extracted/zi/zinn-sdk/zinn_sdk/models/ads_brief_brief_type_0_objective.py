from enum import StrEnum


class AdsBriefBriefType0Objective(StrEnum):
    LEADS = "leads"
    REVENUE = "revenue"

    def __str__(self) -> str:
        return str(self.value)
