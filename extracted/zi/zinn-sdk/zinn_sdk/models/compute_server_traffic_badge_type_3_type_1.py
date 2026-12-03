from enum import StrEnum


class ComputeServerTrafficBadgeType3Type1(StrEnum):
    RUN_OUT = "run_out"
    STOPPED = "stopped"

    def __str__(self) -> str:
        return str(self.value)
