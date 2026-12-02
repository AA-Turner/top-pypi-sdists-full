from enum import StrEnum


class SiteProviderOptionsEdgeDns(StrEnum):
    NONE = "none"
    OPTIONAL = "optional"
    OURS_OR_OWN = "ours_or_own"

    def __str__(self) -> str:
        return str(self.value)
