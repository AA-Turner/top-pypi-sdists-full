from enum import StrEnum


class SiteServiceRefusal(StrEnum):
    NOTAPPLICABLE = "notApplicable"
    NOTSUPPORTED = "notSupported"
    SHAREDSERVICE = "sharedService"
    UNREACHABLE = "unreachable"

    def __str__(self) -> str:
        return str(self.value)
