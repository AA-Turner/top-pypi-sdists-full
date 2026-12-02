from enum import StrEnum


class ListAdminDeletedSitesReason(StrEnum):
    ABANDONED = "abandoned"
    ABUSE = "abuse"
    CUSTOMER = "customer"
    DUNNING = "dunning"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
