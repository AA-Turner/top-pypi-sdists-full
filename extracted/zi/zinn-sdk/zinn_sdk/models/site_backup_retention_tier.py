from enum import StrEnum


class SiteBackupRetentionTier(StrEnum):
    MONTHLY = "monthly"
    VALUE_0 = ""
    WEEKLY = "weekly"

    def __str__(self) -> str:
        return str(self.value)
