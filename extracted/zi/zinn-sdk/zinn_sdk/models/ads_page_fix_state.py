from enum import StrEnum


class AdsPageFixState(StrEnum):
    APPLIED = "applied"
    APPLYING = "applying"
    DISCARDED = "discarded"
    EXPIRED = "expired"
    FAILED = "failed"
    GENERATING = "generating"
    READY = "ready"
    UNDOING = "undoing"
    UNDONE = "undone"

    def __str__(self) -> str:
        return str(self.value)
