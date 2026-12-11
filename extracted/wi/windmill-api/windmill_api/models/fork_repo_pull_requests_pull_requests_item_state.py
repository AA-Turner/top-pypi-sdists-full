from enum import Enum


class ForkRepoPullRequestsPullRequestsItemState(str, Enum):
    CLOSED = "closed"
    DRAFT = "draft"
    MERGED = "merged"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
