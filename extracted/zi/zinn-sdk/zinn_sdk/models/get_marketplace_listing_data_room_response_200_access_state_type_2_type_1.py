from enum import StrEnum


class GetMarketplaceListingDataRoomResponse200AccessStateType2Type1(StrEnum):
    APPROVED = "approved"
    DECLINED = "declined"
    REQUESTED = "requested"
    REVOKED = "revoked"

    def __str__(self) -> str:
        return str(self.value)
