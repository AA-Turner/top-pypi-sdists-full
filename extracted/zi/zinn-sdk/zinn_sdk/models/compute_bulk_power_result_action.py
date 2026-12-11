from enum import StrEnum


class ComputeBulkPowerResultAction(StrEnum):
    REBOOT = "reboot"
    START = "start"
    STOP = "stop"

    def __str__(self) -> str:
        return str(self.value)
