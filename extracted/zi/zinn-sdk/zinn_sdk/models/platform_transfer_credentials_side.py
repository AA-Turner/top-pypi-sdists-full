from enum import StrEnum


class PlatformTransferCredentialsSide(StrEnum):
    SOURCE = "source"
    TARGET = "target"

    def __str__(self) -> str:
        return str(self.value)
