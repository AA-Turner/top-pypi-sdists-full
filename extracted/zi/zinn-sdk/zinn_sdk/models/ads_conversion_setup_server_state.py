from enum import StrEnum


class AdsConversionSetupServerState(StrEnum):
    NOT_CHOSEN = "not_chosen"
    NOT_LINKED = "not_linked"
    NOT_MAPPED = "not_mapped"
    QUEUED = "queued"
    READY = "ready"
    UNREADABLE = "unreadable"
    WAITING = "waiting"
    WORKING = "working"

    def __str__(self) -> str:
        return str(self.value)
