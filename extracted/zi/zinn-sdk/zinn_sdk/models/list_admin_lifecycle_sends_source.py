from enum import StrEnum


class ListAdminLifecycleSendsSource(StrEnum):
    AD = "ad"
    CAMPAIGN = "campaign"
    ORGANIC = "organic"

    def __str__(self) -> str:
        return str(self.value)
