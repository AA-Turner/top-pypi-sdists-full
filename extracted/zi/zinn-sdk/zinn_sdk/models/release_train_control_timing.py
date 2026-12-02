from enum import StrEnum


class ReleaseTrainControlTiming(StrEnum):
    AS_SOON_AS_READY = "as_soon_as_ready"
    QUIET_WINDOW = "quiet_window"

    def __str__(self) -> str:
        return str(self.value)
