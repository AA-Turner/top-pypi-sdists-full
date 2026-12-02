from enum import StrEnum


class TransferAuthCodeAcceptedStatus(StrEnum):
    RETRYING = "retrying"

    def __str__(self) -> str:
        return str(self.value)
