from enum import StrEnum


class SiteRuntimeSecurityReason(StrEnum):
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)
