from enum import StrEnum


class DomainVetSummaryVerdictType1(StrEnum):
    CARE = "care"
    CLEAN = "clean"
    RISK = "risk"

    def __str__(self) -> str:
        return str(self.value)
