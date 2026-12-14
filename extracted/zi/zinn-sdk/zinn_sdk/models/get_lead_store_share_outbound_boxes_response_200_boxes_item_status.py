from enum import StrEnum


class GetLeadStoreShareOutboundBoxesResponse200BoxesItemStatus(StrEnum):
    FULL = "full"
    NEW_BOX_WARMUP = "new_box_warmup"
    PAUSED = "paused"
    RAMPING = "ramping"
    UNVERIFIED = "unverified"
    WARMUP_STOPPED = "warmup_stopped"

    def __str__(self) -> str:
        return str(self.value)
