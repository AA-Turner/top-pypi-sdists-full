from enum import StrEnum


class SeoAutopilotAccessPlatformIdentityKind(StrEnum):
    BUSINESS_ID = "business_id"
    EMAIL = "email"
    PROFILE = "profile"

    def __str__(self) -> str:
        return str(self.value)
