from enum import StrEnum


class ZinnHubDirectPublishPageItemsItemRefusedNichesItem(StrEnum):
    ADULT = "adult"
    CBD = "cbd"
    CRYPTO = "crypto"
    DATING = "dating"
    FOREX = "forex"
    GAMBLING = "gambling"
    LOANS = "loans"
    PHARMA = "pharma"
    VAPE = "vape"

    def __str__(self) -> str:
        return str(self.value)
