from enum import StrEnum

class PullRequestMergeMethod(StrEnum):
    FAST_FORWARD_ONLY = "fast-forward-only"
    MERGE = "merge"
    REBASE = "rebase"
    REBASE_MERGE = "rebase-merge"
    SQUASH = "squash"

    def __str__(self) -> str:
        return str(self.value)
