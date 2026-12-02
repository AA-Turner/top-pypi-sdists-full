from enum import StrEnum


class CdnCrawlerProtectionMode(StrEnum):
    DISABLED = "disabled"
    ENABLED = "enabled"

    def __str__(self) -> str:
        return str(self.value)
