from enum import StrEnum


class AdsRulePreviewHeldItemReason(StrEnum):
    LEARNING = "learning"
    OWNERLOCKED = "ownerLocked"

    def __str__(self) -> str:
        return str(self.value)
