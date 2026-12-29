from enum import StrEnum


class ContainerBackupKind(StrEnum):
    AUTO = "auto"
    ON_DEMAND = "on_demand"

    def __str__(self) -> str:
        return str(self.value)
