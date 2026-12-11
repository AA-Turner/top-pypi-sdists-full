from enum import StrEnum


class SeoAutopilotAccessPlatformState(StrEnum):
    ACTIVE = "active"
    CHECKING = "checking"
    NOT_STARTED = "not_started"
    STOPPED = "stopped"
    WAITING_ON_YOU = "waiting_on_you"

    def __str__(self) -> str:
        return str(self.value)
