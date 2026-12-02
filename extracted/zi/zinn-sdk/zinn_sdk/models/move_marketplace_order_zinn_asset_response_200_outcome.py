from enum import StrEnum


class MoveMarketplaceOrderZinnAssetResponse200Outcome(StrEnum):
    ALREADY_MOVED = "already_moved"
    FAILED = "failed"
    MOVED = "moved"
    REFUSED = "refused"

    def __str__(self) -> str:
        return str(self.value)
