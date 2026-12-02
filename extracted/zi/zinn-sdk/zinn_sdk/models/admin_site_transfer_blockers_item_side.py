from enum import StrEnum


class AdminSiteTransferBlockersItemSide(StrEnum):
    SITE = "site"
    SOURCE = "source"
    TARGET = "target"

    def __str__(self) -> str:
        return str(self.value)
