from enum import StrEnum


class RequestConnectedServerPanelMoveResponse202DataState(StrEnum):
    QUEUED = "queued"
    REQUESTED = "requested"

    def __str__(self) -> str:
        return str(self.value)
