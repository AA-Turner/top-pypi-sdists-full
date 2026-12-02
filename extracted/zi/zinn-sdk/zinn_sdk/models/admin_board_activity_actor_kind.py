from enum import StrEnum


class AdminBoardActivityActorKind(StrEnum):
    AI = "ai"
    AUTOMATION = "automation"
    INTEGRATION = "integration"
    PERSON = "person"
    SYSTEM = "system"

    def __str__(self) -> str:
        return str(self.value)
