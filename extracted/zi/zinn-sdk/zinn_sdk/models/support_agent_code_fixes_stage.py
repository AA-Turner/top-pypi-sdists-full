from enum import StrEnum


class SupportAgentCodeFixesStage(StrEnum):
    CANARY = "canary"
    FLEET = "fleet"
    PROPOSE = "propose"

    def __str__(self) -> str:
        return str(self.value)
