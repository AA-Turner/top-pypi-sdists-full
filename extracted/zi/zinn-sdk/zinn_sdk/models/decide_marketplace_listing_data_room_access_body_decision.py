from enum import StrEnum


class DecideMarketplaceListingDataRoomAccessBodyDecision(StrEnum):
    APPROVE = "approve"
    DECLINE = "decline"
    REVOKE = "revoke"

    def __str__(self) -> str:
        return str(self.value)
