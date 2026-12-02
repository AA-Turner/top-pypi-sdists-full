from enum import StrEnum


class SiteCdnRateLimitRuleAction(StrEnum):
    BLOCK = "block"
    MANAGED_CHALLENGE = "managed_challenge"

    def __str__(self) -> str:
        return str(self.value)
