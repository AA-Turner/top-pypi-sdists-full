from enum import StrEnum


class RevealPlatformTransferCredentialsSide(StrEnum):
    SOURCE = "source"
    TARGET = "target"

    def __str__(self) -> str:
        return str(self.value)
