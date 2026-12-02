from enum import StrEnum


class ComputeServerPowerState(StrEnum):
    OFF = "off"
    ON = "on"
    REBOOTING = "rebooting"
    STARTING = "starting"
    STOPPING = "stopping"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
