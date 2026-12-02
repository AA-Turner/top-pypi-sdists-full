from enum import StrEnum


class PbsLibraryAccountPlan(StrEnum):
    AGENCY = "agency"
    BUSINESS = "business"
    PERSONAL = "personal"

    def __str__(self) -> str:
        return str(self.value)
