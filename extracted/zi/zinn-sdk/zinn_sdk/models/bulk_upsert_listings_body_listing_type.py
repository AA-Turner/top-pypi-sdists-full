from enum import StrEnum


class BulkUpsertListingsBodyListingType(StrEnum):
    GUEST_POST = "guest_post"
    NICHE_EDIT = "niche_edit"

    def __str__(self) -> str:
        return str(self.value)
