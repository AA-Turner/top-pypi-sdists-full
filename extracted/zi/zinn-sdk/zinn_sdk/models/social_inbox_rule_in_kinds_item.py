from enum import StrEnum


class SocialInboxRuleInKindsItem(StrEnum):
    DM = "dm"
    MENTION = "mention"
    QUOTE = "quote"
    REPLY = "reply"
    REVIEW = "review"

    def __str__(self) -> str:
        return str(self.value)
