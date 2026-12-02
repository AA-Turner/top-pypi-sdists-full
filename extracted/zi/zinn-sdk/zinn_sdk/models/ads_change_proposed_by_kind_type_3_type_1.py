from enum import StrEnum


class AdsChangeProposedByKindType3Type1(StrEnum):
    AGENCY = "agency"
    ASK = "ask"
    ASSISTANT = "assistant"
    AUTOMATIC = "automatic"
    INTEGRATION = "integration"
    OTHER = "other"
    PERSON = "person"
    SUPPORT = "support"

    def __str__(self) -> str:
        return str(self.value)
