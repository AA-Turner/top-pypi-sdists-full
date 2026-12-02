from enum import StrEnum


class AdsNoticeMatchItemsItemKind(StrEnum):
    ADGROUP = "adGroup"
    CAMPAIGN = "campaign"

    def __str__(self) -> str:
        return str(self.value)
