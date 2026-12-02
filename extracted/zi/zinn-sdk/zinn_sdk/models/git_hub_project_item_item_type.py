from enum import StrEnum


class GitHubProjectItemItemType(StrEnum):
    DRAFT_ISSUE = "DRAFT_ISSUE"
    ISSUE = "ISSUE"
    PULL_REQUEST = "PULL_REQUEST"
    REDACTED = "REDACTED"

    def __str__(self) -> str:
        return str(self.value)
