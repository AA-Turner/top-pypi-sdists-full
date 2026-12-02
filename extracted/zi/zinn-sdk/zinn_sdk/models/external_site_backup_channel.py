from enum import StrEnum


class ExternalSiteBackupChannel(StrEnum):
    CONNECTOR = "connector"
    SSH = "ssh"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
