from enum import StrEnum


class AdminSiteMigrationOwner(StrEnum):
    CUSTOMER = "customer"
    STAFF = "staff"
    SUPPORT = "support"

    def __str__(self) -> str:
        return str(self.value)
