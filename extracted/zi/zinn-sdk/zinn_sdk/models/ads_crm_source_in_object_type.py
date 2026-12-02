from enum import StrEnum


class AdsCrmSourceInObjectType(StrEnum):
    LEAD = "Lead"
    OPPORTUNITY = "Opportunity"

    def __str__(self) -> str:
        return str(self.value)
