from enum import StrEnum


class SyndicationOAuthRefusalCode(StrEnum):
    APPNOTCONFIGURED = "appNotConfigured"

    def __str__(self) -> str:
        return str(self.value)
