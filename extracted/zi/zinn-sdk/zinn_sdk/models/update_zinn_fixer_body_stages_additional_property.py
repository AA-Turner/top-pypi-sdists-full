from enum import StrEnum


class UpdateZinnFixerBodyStagesAdditionalProperty(StrEnum):
    CANARY = "canary"
    FLEET = "fleet"
    OFF = "off"
    PROPOSE = "propose"

    def __str__(self) -> str:
        return str(self.value)
