from enum import StrEnum


class SeoAutopilotMentionKind(StrEnum):
    FORUM = "forum"
    MENTION = "mention"

    def __str__(self) -> str:
        return str(self.value)
