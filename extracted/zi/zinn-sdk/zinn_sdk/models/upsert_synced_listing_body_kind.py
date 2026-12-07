from enum import StrEnum


class UpsertSyncedListingBodyKind(StrEnum):
    DOMAIN = "domain"
    ONLINE_BUSINESS = "online_business"
    WEBSITE = "website"

    def __str__(self) -> str:
        return str(self.value)
