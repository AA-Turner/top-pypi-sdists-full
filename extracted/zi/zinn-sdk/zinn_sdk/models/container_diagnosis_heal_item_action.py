from enum import StrEnum


class ContainerDiagnosisHealItemAction(StrEnum):
    RESTART = "restart"
    ROLLBACK_TO_LAST_LIVE = "rollback_to_last_live"

    def __str__(self) -> str:
        return str(self.value)
