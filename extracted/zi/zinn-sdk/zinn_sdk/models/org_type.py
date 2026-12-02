from enum import StrEnum


class OrgType(StrEnum):
    CUSTOMER = "customer"
    RESELLER = "reseller"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
