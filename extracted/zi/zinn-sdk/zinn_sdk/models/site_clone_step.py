from enum import StrEnum


class SiteCloneStep(StrEnum):
    COPYING = "copying"
    DONE = "done"
    FAILED = "failed"
    RESTORING = "restoring"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
