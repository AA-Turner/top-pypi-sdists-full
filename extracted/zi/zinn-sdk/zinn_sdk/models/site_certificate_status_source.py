from enum import StrEnum


class SiteCertificateStatusSource(StrEnum):
    ACME = "acme"
    CLOUDFLARE_ORIGIN_CA = "cloudflare_origin_ca"
    UPLOADED = "uploaded"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
