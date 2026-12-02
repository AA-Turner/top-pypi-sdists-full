from enum import StrEnum


class SlaPolicyExclusionsItem(StrEnum):
    CUSTOMER = "customer"
    FORCE_MAJEURE = "force_majeure"
    MAINTENANCE = "maintenance"

    def __str__(self) -> str:
        return str(self.value)
