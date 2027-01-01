from enum import StrEnum

class GitHubAppWebhook(StrEnum):
    NOT_SET = "not_set"
    SET = "set"
    UNMANAGED = "unmanaged"

    def __str__(self) -> str:
        return str(self.value)
