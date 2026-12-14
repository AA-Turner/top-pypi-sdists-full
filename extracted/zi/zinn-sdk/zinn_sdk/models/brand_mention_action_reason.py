from enum import StrEnum


class BrandMentionActionReason(StrEnum):
    DIRECTORY_LISTING = "directory_listing"
    NEGATIVE_CLAIM = "negative_claim"
    NO_REVIEWS_YET = "no_reviews_yet"
    OUTDATED_COPY = "outdated_copy"
    PRESS_RELEASE = "press_release"

    def __str__(self) -> str:
        return str(self.value)
