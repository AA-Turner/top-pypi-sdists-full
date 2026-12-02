from enum import StrEnum


class AiRecipeWriteCapabilityPolicy(StrEnum):
    ASK = "ask"
    DEGRADE = "degrade"
    REFUSE = "refuse"

    def __str__(self) -> str:
        return str(self.value)
