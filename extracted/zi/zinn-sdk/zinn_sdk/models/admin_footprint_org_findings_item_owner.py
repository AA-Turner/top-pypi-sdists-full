from enum import StrEnum


class AdminFootprintOrgFindingsItemOwner(StrEnum):
    CUSTOMER = "customer"
    PLATFORM = "platform"

    def __str__(self) -> str:
        return str(self.value)
