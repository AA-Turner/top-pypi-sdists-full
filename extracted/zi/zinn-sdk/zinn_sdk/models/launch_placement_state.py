from enum import StrEnum


class LaunchPlacementState(StrEnum):
    HELD = "held"
    LIVE = "live"
    OPENED = "opened"
    REFUSED = "refused"
    SCHEDULED = "scheduled"
    SENT = "sent"
    TAKEN_DOWN = "taken_down"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
