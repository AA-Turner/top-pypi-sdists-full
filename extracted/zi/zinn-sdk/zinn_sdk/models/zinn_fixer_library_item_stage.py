from enum import StrEnum


class ZinnFixerLibraryItemStage(StrEnum):
    CANARY = "canary"
    FLEET = "fleet"
    OFF = "off"
    PROPOSE = "propose"

    def __str__(self) -> str:
        return str(self.value)
