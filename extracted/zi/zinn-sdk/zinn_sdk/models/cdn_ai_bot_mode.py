from enum import StrEnum


class CdnAiBotMode(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"
    DISABLED = "disabled"
    MANAGED_CHALLENGE = "managed_challenge"

    def __str__(self) -> str:
        return str(self.value)
