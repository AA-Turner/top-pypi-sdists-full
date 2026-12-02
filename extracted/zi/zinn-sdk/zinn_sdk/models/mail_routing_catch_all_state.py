from enum import StrEnum


class MailRoutingCatchAllState(StrEnum):
    DISABLED = "disabled"
    LIVE = "live"
    NOT_LIVE = "not_live"
    PENDING = "pending"
    VALUE_0 = ""
    VENDOR = "vendor"

    def __str__(self) -> str:
        return str(self.value)
