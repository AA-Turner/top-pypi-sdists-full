from enum import StrEnum


class EmailMarketingColdMailboxAuthMode(StrEnum):
    OAUTH_GOOGLE = "oauth_google"
    OAUTH_MICROSOFT = "oauth_microsoft"
    PASSWORD = "password"

    def __str__(self) -> str:
        return str(self.value)
