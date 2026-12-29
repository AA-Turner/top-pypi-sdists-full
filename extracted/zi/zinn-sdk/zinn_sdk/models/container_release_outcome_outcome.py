from enum import StrEnum


class ContainerReleaseOutcomeOutcome(StrEnum):
    DIED = "died"
    REPLACED = "replaced"
    STARTED = "started"
    STARTING = "starting"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
