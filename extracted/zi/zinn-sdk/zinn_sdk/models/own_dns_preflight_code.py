from enum import StrEnum


class OwnDnsPreflightCode(StrEnum):
    CANNOT_EDIT = "cannot_edit"
    NO_ACCOUNT = "no_account"
    NS_MISMATCH = "ns_mismatch"
    NS_UNKNOWN = "ns_unknown"
    OK = "ok"
    PROVIDER_ERROR = "provider_error"
    UNCHECKED = "unchecked"
    ZONE_MISSING = "zone_missing"

    def __str__(self) -> str:
        return str(self.value)
