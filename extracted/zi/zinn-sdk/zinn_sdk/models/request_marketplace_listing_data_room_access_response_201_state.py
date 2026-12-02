from enum import StrEnum


class RequestMarketplaceListingDataRoomAccessResponse201State(StrEnum):
    APPROVED = "approved"
    DECLINED = "declined"
    REQUESTED = "requested"
    REVOKED = "revoked"

    def __str__(self) -> str:
        return str(self.value)
