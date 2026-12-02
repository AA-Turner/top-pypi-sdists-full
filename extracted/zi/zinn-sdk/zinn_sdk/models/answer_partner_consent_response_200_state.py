from enum import StrEnum


class AnswerPartnerConsentResponse200State(StrEnum):
    ACTIVE = "active"
    DECLINED = "declined"

    def __str__(self) -> str:
        return str(self.value)
