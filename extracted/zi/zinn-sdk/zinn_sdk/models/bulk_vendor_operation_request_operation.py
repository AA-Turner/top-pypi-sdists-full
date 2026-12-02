from enum import StrEnum


class BulkVendorOperationRequestOperation(StrEnum):
    BLOCK_IP = "block_ip"
    CACHE_PURGE = "cache_purge"
    MALWARE_SCAN = "malware_scan"
    SITEMAP = "sitemap"

    def __str__(self) -> str:
        return str(self.value)
