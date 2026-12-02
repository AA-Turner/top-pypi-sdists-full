from enum import StrEnum


class DecideMarketplaceListingDataRoomAccessResponse200State(StrEnum):
    APPROVED = "approved"
    DECLINED = "declined"
    REQUESTED = "requested"
    REVOKED = "revoked"

    def __str__(self) -> str:
        return str(self.value)
