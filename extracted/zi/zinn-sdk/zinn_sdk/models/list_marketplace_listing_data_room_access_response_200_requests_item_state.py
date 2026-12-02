from enum import StrEnum


class ListMarketplaceListingDataRoomAccessResponse200RequestsItemState(StrEnum):
    APPROVED = "approved"
    DECLINED = "declined"
    REQUESTED = "requested"
    REVOKED = "revoked"

    def __str__(self) -> str:
        return str(self.value)
