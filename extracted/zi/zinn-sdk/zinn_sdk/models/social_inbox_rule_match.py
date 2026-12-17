from enum import StrEnum


class SocialInboxRuleMatch(StrEnum):
    ALL = "all"
    ANY = "any"
    EVERY = "every"

    def __str__(self) -> str:
        return str(self.value)
