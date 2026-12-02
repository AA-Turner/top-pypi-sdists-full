from enum import StrEnum


class AdsAiMaxCampaignVerdict(StrEnum):
    BELOW = "below"
    LEARNING = "learning"
    NONE = "none"
    NO_KEYWORD_RETURN = "no_keyword_return"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
