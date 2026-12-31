from enum import StrEnum


class ContainerFreeDatabaseStepType2Type1(StrEnum):
    SECURING = "securing"
    STARTING = "starting"

    def __str__(self) -> str:
        return str(self.value)
