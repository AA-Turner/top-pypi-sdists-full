from enum import StrEnum


class SiteTranslationServedState(StrEnum):
    ACTIVE = "active"
    DISABLED = "disabled"
    OVER_ALLOWANCE = "over_allowance"
    PAUSED_STANDING = "paused_standing"

    def __str__(self) -> str:
        return str(self.value)
