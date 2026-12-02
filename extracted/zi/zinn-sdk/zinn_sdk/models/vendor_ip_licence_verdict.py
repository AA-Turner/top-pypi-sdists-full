from enum import StrEnum


class VendorIpLicenceVerdict(StrEnum):
    DOUBLE_PAID = "double_paid"
    MATCHED = "matched"
    ORPHANED = "orphaned"
    SPARE = "spare"
    STALE = "stale"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
