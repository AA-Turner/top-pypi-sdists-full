from enum import StrEnum


class GitHubWebhookState(StrEnum):
    AUTOMATIC = "automatic"
    FAILED = "failed"
    MANUAL = "manual"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
