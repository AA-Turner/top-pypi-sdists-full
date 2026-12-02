from enum import StrEnum


class SiteEnforcementRequestStatus(StrEnum):
    QUARANTINED = "quarantined"
    RESTRICTED = "restricted"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
