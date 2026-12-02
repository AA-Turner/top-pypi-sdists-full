from enum import StrEnum


class FleetAgentKind(StrEnum):
    CONTROL_PLANE = "control_plane"
    WORKER_HOST = "worker_host"

    def __str__(self) -> str:
        return str(self.value)
