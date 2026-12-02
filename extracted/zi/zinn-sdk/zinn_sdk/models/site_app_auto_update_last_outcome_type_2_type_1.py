from enum import StrEnum


class SiteAppAutoUpdateLastOutcomeType2Type1(StrEnum):
    CURRENT = "current"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    UPDATED = "updated"

    def __str__(self) -> str:
        return str(self.value)
