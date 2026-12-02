from enum import StrEnum


class SyndicationPlanWriteWriteMode(StrEnum):
    AI_PER_CHANNEL = "ai_per_channel"
    ONE_TEXT = "one_text"

    def __str__(self) -> str:
        return str(self.value)
