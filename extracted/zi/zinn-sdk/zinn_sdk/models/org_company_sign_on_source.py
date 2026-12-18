from enum import StrEnum


class OrgCompanySignOnSource(StrEnum):
    ADDON = "addon"
    GRANDFATHERED = "grandfathered"
    NONE = "none"
    PLAN = "plan"
    RESELLER = "reseller"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
