from enum import StrEnum


class AiRecipeCapabilityPolicy(StrEnum):
    ASK = "ask"
    DEGRADE = "degrade"
    REFUSE = "refuse"

    def __str__(self) -> str:
        return str(self.value)
