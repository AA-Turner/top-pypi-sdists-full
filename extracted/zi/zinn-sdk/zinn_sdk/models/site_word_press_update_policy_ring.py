from enum import StrEnum


class SiteWordPressUpdatePolicyRing(StrEnum):
    CANARY = "canary"
    EARLY = "early"
    GENERAL = "general"

    def __str__(self) -> str:
        return str(self.value)
