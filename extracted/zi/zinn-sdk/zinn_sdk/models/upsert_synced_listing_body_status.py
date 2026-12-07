from enum import StrEnum


class UpsertSyncedListingBodyStatus(StrEnum):
    LIVE = "live"
    PAUSED = "paused"
    SOLD = "sold"
    UNDER_OFFER = "under_offer"
    WITHDRAWN = "withdrawn"

    def __str__(self) -> str:
        return str(self.value)
