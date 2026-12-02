from enum import StrEnum


class AdsAudienceConsentTermsAcceptedByKindType3Type1(StrEnum):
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
