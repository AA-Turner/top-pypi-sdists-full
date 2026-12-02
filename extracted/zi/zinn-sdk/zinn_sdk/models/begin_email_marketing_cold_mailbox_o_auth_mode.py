from enum import StrEnum


class BeginEmailMarketingColdMailboxOAuthMode(StrEnum):
    OAUTH_GOOGLE = "oauth_google"
    OAUTH_MICROSOFT = "oauth_microsoft"

    def __str__(self) -> str:
        return str(self.value)
