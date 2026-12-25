from enum import StrEnum


class ContainerAppUpdateProcessesItemKind(StrEnum):
    CRON = "cron"
    WORKER = "worker"

    def __str__(self) -> str:
        return str(self.value)
