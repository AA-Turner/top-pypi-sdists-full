from enum import StrEnum


class FootprintSiteHistoryResultsItemFindingsItemOwner(StrEnum):
    CUSTOMER = "customer"
    PLATFORM = "platform"

    def __str__(self) -> str:
        return str(self.value)
