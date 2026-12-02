from enum import StrEnum


class ComputeAddOnAssignmentAppliesAt(StrEnum):
    ANY_TIME = "any_time"
    BUILD = "build"
    RUNNING = "running"
    RUNNING_REBOOT = "running_reboot"

    def __str__(self) -> str:
        return str(self.value)
