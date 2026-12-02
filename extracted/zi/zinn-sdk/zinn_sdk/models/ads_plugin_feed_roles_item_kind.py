from enum import StrEnum


class AdsPluginFeedRolesItemKind(StrEnum):
    ACTIVATION = "activation"
    PURCHASE = "purchase"
    RENEWAL = "renewal"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
