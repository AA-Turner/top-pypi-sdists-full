from enum import StrEnum


class ZinnHubDirectPublishOrderRefusalErrorRefusedNichesItem(StrEnum):
    ADULT = "adult"
    CBD = "cbd"
    CRYPTO = "crypto"
    DATING = "dating"
    FINANCE_GENERAL = "finance_general"
    FOREX = "forex"
    GAMBLING = "gambling"
    HEALTH_MEDICAL = "health_medical"
    IPTV = "iptv"
    LOANS = "loans"
    PHARMA = "pharma"
    VAPE = "vape"

    def __str__(self) -> str:
        return str(self.value)
