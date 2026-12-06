from enum import StrEnum


class ListEmailMarketingCampaignsSort(StrEnum):
    NAME = "name"
    NEWEST = "newest"
    OLDEST = "oldest"

    def __str__(self) -> str:
        return str(self.value)
