from enum import StrEnum


class SiteCdnBudgetState(StrEnum):
    ACTIVE = "active"
    PAUSED_ADMIN = "paused_admin"
    PAUSED_CAP = "paused_cap"
    PAUSED_STANDING = "paused_standing"

    def __str__(self) -> str:
        return str(self.value)
