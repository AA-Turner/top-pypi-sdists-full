from enum import StrEnum


class SiteInstallStateRetryReason(StrEnum):
    COOLDOWN = "cooldown"
    DONE = "done"
    NOT_IN_GOOD_STANDING = "not_in_good_standing"
    NOT_RETRYABLE = "not_retryable"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
