from enum import StrEnum


class EmailMarketingAiWriteRequestTone(StrEnum):
    CALM = "calm"
    FRIENDLY = "friendly"
    PLAYFUL = "playful"
    PROFESSIONAL = "professional"
    URGENT = "urgent"

    def __str__(self) -> str:
        return str(self.value)
