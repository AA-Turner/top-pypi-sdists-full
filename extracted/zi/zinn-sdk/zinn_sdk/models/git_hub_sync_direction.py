from enum import StrEnum


class GitHubSyncDirection(StrEnum):
    BOTH = "both"
    PULL = "pull"

    def __str__(self) -> str:
        return str(self.value)
