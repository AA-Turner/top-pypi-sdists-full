from enum import StrEnum


class SeoListingPackDirectoriesItemStatus(StrEnum):
    ALREADY = "already"
    AWAITING_SITE = "awaiting_site"
    CREDITED = "credited"
    IN_PROGRESS = "in_progress"
    LIVE = "live"

    def __str__(self) -> str:
        return str(self.value)
