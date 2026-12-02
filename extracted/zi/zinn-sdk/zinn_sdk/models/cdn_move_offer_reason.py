from enum import StrEnum


class CdnMoveOfferReason(StrEnum):
    TARGET_SUSPENDED = "target_suspended"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
