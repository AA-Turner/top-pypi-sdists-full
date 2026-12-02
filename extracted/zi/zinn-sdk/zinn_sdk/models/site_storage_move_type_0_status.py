from enum import StrEnum


class SiteStorageMoveType0Status(StrEnum):
    CHARGED = "charged"
    FAILED = "failed"
    MOVING = "moving"

    def __str__(self) -> str:
        return str(self.value)
