from enum import StrEnum


class SetAdsBriefBodyObjective(StrEnum):
    LEADS = "leads"
    REVENUE = "revenue"

    def __str__(self) -> str:
        return str(self.value)
