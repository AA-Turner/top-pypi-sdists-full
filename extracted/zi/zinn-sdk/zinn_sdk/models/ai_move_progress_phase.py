from enum import StrEnum


class AiMoveProgressPhase(StrEnum):
    CANCELLED = "cancelled"
    CONNECTING = "connecting"
    COPYING_FILES = "copying_files"
    FAILED = "failed"
    INSTALLING = "installing"
    LISTING = "listing"
    READY = "ready"
    TESTING = "testing"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
