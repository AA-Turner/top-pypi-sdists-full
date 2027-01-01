from enum import StrEnum

class ClosingIssueKind(StrEnum):
    ISSUE = "issue"
    PULLREQUEST = "pullRequest"

    def __str__(self) -> str:
        return str(self.value)
