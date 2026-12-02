from enum import StrEnum


class ListAdminSitesOwner(StrEnum):
    ALL = "all"
    CUSTOMERS = "customers"
    OURS = "ours"

    def __str__(self) -> str:
        return str(self.value)
