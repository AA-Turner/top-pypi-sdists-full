from enum import StrEnum


class ZinnFixerLibraryItemMaxStage(StrEnum):
    FLEET = "fleet"
    PROPOSE = "propose"

    def __str__(self) -> str:
        return str(self.value)
