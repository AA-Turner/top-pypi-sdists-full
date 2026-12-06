from enum import StrEnum


class ComputeServerLiteSpeedTuningRefusalType2Type1(StrEnum):
    LITESPEEDTUNINGNOTENTERPRISE = "litespeedTuningNotEnterprise"
    LITESPEEDTUNINGNOTMANAGED = "litespeedTuningNotManaged"

    def __str__(self) -> str:
        return str(self.value)
