from enum import StrEnum


class EmailMarketingDedicatedIpListItemsItemState(StrEnum):
    ACTIVE = "active"
    HELD = "held"
    RESERVED = "reserved"
    WARMING = "warming"

    def __str__(self) -> str:
        return str(self.value)
