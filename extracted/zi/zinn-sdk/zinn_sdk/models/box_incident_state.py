from enum import StrEnum


class BoxIncidentState(StrEnum):
    CLOSED = "closed"
    DOWN = "down"
    POWER_ACTION = "power_action"
    REBUILDING = "rebuilding"
    REBUILD_NEEDED = "rebuild_needed"
    RECOVERED = "recovered"
    TICKETED = "ticketed"

    def __str__(self) -> str:
        return str(self.value)
