from enum import StrEnum


class CdnSwapRequestToVendor(StrEnum):
    BUNNYCDN = "bunnycdn"
    CDN77 = "cdn77"
    CLOUDFLARE = "cloudflare"
    FASTLY = "fastly"
    GCORE = "gcore"
    KEYCDN = "keycdn"

    def __str__(self) -> str:
        return str(self.value)
