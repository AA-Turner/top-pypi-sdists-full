from enum import StrEnum


class ListAdsChatChannelsResponse200AlertsItem(StrEnum):
    ALERTS = "alerts"
    CHANGES = "changes"
    NEEDS = "needs"

    def __str__(self) -> str:
        return str(self.value)
