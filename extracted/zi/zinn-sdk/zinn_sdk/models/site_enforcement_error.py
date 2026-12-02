from enum import StrEnum


class SiteEnforcementError(StrEnum):
    CONFIG_REJECTED = "config_rejected"
    START_UNCONFIRMED = "start_unconfirmed"
    STOP_UNCONFIRMED = "stop_unconfirmed"
    UNVERIFIED = "unverified"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
