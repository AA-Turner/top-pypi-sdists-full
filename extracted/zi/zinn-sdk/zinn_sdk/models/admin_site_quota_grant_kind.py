from enum import StrEnum


class AdminSiteQuotaGrantKind(StrEnum):
    PURCHASED = "purchased"
    STAFF_FREE = "staff_free"

    def __str__(self) -> str:
        return str(self.value)
