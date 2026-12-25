from enum import StrEnum


class GetContainerProcessesResponse200ProcessesItemKind(StrEnum):
    CRON = "cron"
    WORKER = "worker"

    def __str__(self) -> str:
        return str(self.value)
