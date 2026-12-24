from enum import StrEnum


class ListSeoAutopilotMentionsState(StrEnum):
    POSTED = "posted"
    QUEUED = "queued"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
