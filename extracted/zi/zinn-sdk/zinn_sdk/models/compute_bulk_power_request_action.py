from enum import StrEnum


class ComputeBulkPowerRequestAction(StrEnum):
    REBOOT = "reboot"
    START = "start"
    STOP = "stop"

    def __str__(self) -> str:
        return str(self.value)
