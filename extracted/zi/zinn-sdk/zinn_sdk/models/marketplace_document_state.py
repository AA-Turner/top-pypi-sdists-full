from enum import StrEnum


class MarketplaceDocumentState(StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"
    UPLOADED = "uploaded"

    def __str__(self) -> str:
        return str(self.value)
