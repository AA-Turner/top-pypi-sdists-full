from enum import StrEnum


class SyndicationChannelAuthKind(StrEnum):
    OAUTH = "oauth"
    TOKEN = "token"
    WEBHOOK = "webhook"

    def __str__(self) -> str:
        return str(self.value)
