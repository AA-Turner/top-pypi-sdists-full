from enum import StrEnum


class AdminLifecycleOrgSourceClass(StrEnum):
    AD = "ad"
    CAMPAIGN = "campaign"
    ORGANIC = "organic"

    def __str__(self) -> str:
        return str(self.value)
