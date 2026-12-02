from enum import StrEnum


class UpdateStaffIpAllowEntryScope(StrEnum):
    STAFF_INFRA = "staff_infra"
    STAFF_SITE = "staff_site"

    def __str__(self) -> str:
        return str(self.value)
