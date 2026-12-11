from enum import StrEnum


class PostLeadStoreShareOutboundHoldResponse200Action(StrEnum):
    HOLD = "hold"
    RELEASE = "release"

    def __str__(self) -> str:
        return str(self.value)
