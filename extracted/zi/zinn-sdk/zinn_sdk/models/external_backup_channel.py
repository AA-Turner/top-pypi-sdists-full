from enum import StrEnum


class ExternalBackupChannel(StrEnum):
    CONNECTOR = "connector"
    SSH = "ssh"

    def __str__(self) -> str:
        return str(self.value)
