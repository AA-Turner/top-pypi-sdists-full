from enum import StrEnum


class ContainerAiPricesItemLevel(StrEnum):
    BETTER = "better"
    STANDARD = "standard"

    def __str__(self) -> str:
        return str(self.value)
