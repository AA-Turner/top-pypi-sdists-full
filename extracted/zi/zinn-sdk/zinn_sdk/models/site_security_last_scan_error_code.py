from enum import StrEnum


class SiteSecurityLastScanErrorCode(StrEnum):
    SCANNER_MISSING = "scanner_missing"
    SCANNER_UNREACHABLE = "scanner_unreachable"
    SCAN_CONFLICT = "scan_conflict"
    SCAN_FAILED = "scan_failed"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
