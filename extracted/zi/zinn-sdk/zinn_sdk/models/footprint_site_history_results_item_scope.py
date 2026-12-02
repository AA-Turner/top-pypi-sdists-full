from enum import StrEnum


class FootprintSiteHistoryResultsItemScope(StrEnum):
    ACCOUNT = "account"
    CUSTOM = "custom"
    GROUP = "group"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
