from enum import StrEnum


class PartnerHostingSlotReplaceableSitesItemReplaceableReason(StrEnum):
    EMPTY_STARTER = "empty_starter"
    TEMPORARY_HOST = "temporary_host"

    def __str__(self) -> str:
        return str(self.value)
