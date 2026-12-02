from enum import StrEnum


class AdsPlanClickShieldSource(StrEnum):
    ADDON = "addon"
    HOSTING = "hosting"
    NONE = "none"
    PLAN = "plan"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
