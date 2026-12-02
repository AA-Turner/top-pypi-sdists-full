from enum import StrEnum


class GitHubProjectNoticeKind(StrEnum):
    OVERDUE = "overdue"
    STALE = "stale"
    WIP_EXCEEDED = "wip_exceeded"

    def __str__(self) -> str:
        return str(self.value)
