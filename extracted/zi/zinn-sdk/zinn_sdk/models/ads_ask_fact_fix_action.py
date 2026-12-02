from enum import StrEnum


class AdsAskFactFixAction(StrEnum):
    PAUSE_CAMPAIGN = "pause_campaign"
    PAUSE_KEYWORD = "pause_keyword"

    def __str__(self) -> str:
        return str(self.value)
