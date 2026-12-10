from enum import StrEnum


class SiteAppChecksChecksItemCategory(StrEnum):
    HEALTH = "health"
    SECURITY = "security"

    def __str__(self) -> str:
        return str(self.value)
