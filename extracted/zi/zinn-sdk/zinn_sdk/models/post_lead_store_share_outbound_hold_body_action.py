from enum import StrEnum


class PostLeadStoreShareOutboundHoldBodyAction(StrEnum):
    HOLD = "hold"
    RELEASE = "release"

    def __str__(self) -> str:
        return str(self.value)
