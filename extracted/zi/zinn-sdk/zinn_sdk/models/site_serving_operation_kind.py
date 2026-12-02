from enum import StrEnum


class SiteServingOperationKind(StrEnum):
    QUARANTINE = "quarantine"
    RESTRICT = "restrict"
    SUSPEND = "suspend"
    UNSUSPEND = "unsuspend"

    def __str__(self) -> str:
        return str(self.value)
