from enum import StrEnum


class EmailMarketingColdStepAiDraftRequestTone(StrEnum):
    CALM = "calm"
    FRIENDLY = "friendly"
    PLAYFUL = "playful"
    PROFESSIONAL = "professional"
    URGENT = "urgent"

    def __str__(self) -> str:
        return str(self.value)
