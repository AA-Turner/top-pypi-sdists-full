from enum import StrEnum


class ResellerProgramPendingReasonType2Type1(StrEnum):
    EMAIL_UNVERIFIED = "email_unverified"
    NOT_TOP_LEVEL = "not_top_level"
    ORG_INACTIVE = "org_inactive"

    def __str__(self) -> str:
        return str(self.value)
