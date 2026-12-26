from enum import StrEnum


class PublicTldPriceRowTransferTermType3Type1(StrEnum):
    EXTENDS = "extends"
    RESTARTS = "restarts"
    UNCHANGED = "unchanged"

    def __str__(self) -> str:
        return str(self.value)
