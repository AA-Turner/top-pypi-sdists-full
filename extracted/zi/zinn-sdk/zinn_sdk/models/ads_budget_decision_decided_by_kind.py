from enum import StrEnum


class AdsBudgetDecisionDecidedByKind(StrEnum):
    AGENCY = "agency"
    ASSISTANT = "assistant"
    AUTOMATIC = "automatic"
    FORMER_MEMBER = "former_member"
    INTEGRATION = "integration"
    OTHER = "other"
    PERSON = "person"
    SUPPORT = "support"

    def __str__(self) -> str:
        return str(self.value)
