from enum import StrEnum


class BrandMentionActionKind(StrEnum):
    CLAIM_LISTING = "claim_listing"
    CORRECTION_REQUEST = "correction_request"
    NO_ACTION = "no_action"
    UPDATE_REQUEST = "update_request"

    def __str__(self) -> str:
        return str(self.value)
