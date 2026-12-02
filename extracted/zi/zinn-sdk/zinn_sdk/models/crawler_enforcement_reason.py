from enum import StrEnum


class CrawlerEnforcementReason(StrEnum):
    EDGE_HOST = "edge_host"
    EXTERNAL_HOST = "external_host"
    FAILED = "failed"
    NEVER_APPLIED = "never_applied"
    PENDING = "pending"
    UNSUPPORTED_DRIVER = "unsupported_driver"
    VALUE_0 = ""
    VENDOR_PLATFORM = "vendor_platform"

    def __str__(self) -> str:
        return str(self.value)
