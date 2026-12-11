from enum import Enum


class ListForkPullRequestsResponse200ItemPullRequestsItemState(str, Enum):
    CLOSED = "closed"
    DRAFT = "draft"
    MERGED = "merged"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
