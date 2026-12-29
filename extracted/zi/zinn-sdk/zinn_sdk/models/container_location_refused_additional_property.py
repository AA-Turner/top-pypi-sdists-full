from enum import StrEnum


class ContainerLocationRefusedAdditionalProperty(StrEnum):
    CLOSED = "closed"
    FULL = "full"
    PAID_ONLY = "paid_only"
    TOO_BIG = "too_big"

    def __str__(self) -> str:
        return str(self.value)
