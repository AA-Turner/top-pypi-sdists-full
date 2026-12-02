from enum import StrEnum


class AdsPluginFeedRolesItemRole(StrEnum):
    INSTALL = "install"
    PURCHASE = "purchase"
    RENEWAL = "renewal"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
