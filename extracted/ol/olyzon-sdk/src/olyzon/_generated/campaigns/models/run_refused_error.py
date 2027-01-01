from enum import StrEnum


class RunRefusedError(StrEnum):
    PREVIEW_EXPIRED = "preview_expired"
    PREVIEW_FAILED = "preview_failed"
    REFRESH_EXPIRED = "refresh_expired"
    REFRESH_FAILED = "refresh_failed"
    RUN_IN_PROGRESS = "run_in_progress"
    STATE_MOVED = "state_moved"
    STATE_UNKNOWN = "state_unknown"

    def __str__(self) -> str:
        return str(self.value)
