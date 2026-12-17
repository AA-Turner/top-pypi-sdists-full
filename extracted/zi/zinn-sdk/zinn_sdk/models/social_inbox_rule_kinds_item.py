from enum import StrEnum


class SocialInboxRuleKindsItem(StrEnum):
    DM = "dm"
    MENTION = "mention"
    QUOTE = "quote"
    REPLY = "reply"
    REVIEW = "review"

    def __str__(self) -> str:
        return str(self.value)
