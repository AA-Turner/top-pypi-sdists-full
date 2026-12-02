from enum import StrEnum


class AdminFootprintRunScope(StrEnum):
    ACCOUNT = "account"
    CUSTOM = "custom"
    GROUP = "group"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
