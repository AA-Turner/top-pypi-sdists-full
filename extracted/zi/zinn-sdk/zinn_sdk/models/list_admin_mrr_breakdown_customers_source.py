from enum import StrEnum


class ListAdminMrrBreakdownCustomersSource(StrEnum):
    ADDON = "addon"
    CHARGE = "charge"
    DOMAIN = "domain"
    PLAN = "plan"

    def __str__(self) -> str:
        return str(self.value)
