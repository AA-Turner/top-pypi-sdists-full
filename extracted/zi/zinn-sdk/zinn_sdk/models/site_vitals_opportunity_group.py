from enum import StrEnum


class SiteVitalsOpportunityGroup(StrEnum):
    DIAGNOSTIC = "diagnostic"
    OPPORTUNITY = "opportunity"
    PASSED = "passed"

    def __str__(self) -> str:
        return str(self.value)
