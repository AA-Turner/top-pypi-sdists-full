from enum import StrEnum


class AdsAutopilotDecisionsHeldBackItemCode(StrEnum):
    DECISIONHELD = "decisionHeld"
    DECISIONPINNED = "decisionPinned"
    DECISIONPROTECTED = "decisionProtected"

    def __str__(self) -> str:
        return str(self.value)
