from enum import StrEnum


class EmailMarketingColdOverviewOauthModesItem(StrEnum):
    OAUTH_GOOGLE = "oauth_google"
    OAUTH_MICROSOFT = "oauth_microsoft"

    def __str__(self) -> str:
        return str(self.value)
