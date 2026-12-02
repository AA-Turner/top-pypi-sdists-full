from enum import StrEnum


class SwitchSubscriptionTermRequestInterval(StrEnum):
    ANNUAL = "annual"

    def __str__(self) -> str:
        return str(self.value)
