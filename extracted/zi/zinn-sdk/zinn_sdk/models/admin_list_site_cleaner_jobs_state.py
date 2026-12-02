from enum import StrEnum


class AdminListSiteCleanerJobsState(StrEnum):
    DONE = "done"
    FAILED = "failed"
    NOTHING = "nothing"
    QUEUED = "queued"
    RESTORED = "restored"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
