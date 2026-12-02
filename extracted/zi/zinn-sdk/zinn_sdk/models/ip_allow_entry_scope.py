from enum import StrEnum


class IpAllowEntryScope(StrEnum):
    CUSTOMER_SITE = "customer_site"
    STAFF_INFRA = "staff_infra"
    STAFF_SITE = "staff_site"

    def __str__(self) -> str:
        return str(self.value)
