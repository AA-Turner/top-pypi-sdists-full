from enum import StrEnum


class PbsKitFormat(StrEnum):
    PBS_KIT1 = "pbs-kit/1"

    def __str__(self) -> str:
        return str(self.value)
