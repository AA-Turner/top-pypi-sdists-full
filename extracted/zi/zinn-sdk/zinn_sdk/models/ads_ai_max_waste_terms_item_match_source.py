from enum import StrEnum


class AdsAiMaxWasteTermsItemMatchSource(StrEnum):
    AI_MAX_BROAD_MATCH = "AI_MAX_BROAD_MATCH"
    AI_MAX_KEYWORDLESS = "AI_MAX_KEYWORDLESS"

    def __str__(self) -> str:
        return str(self.value)
