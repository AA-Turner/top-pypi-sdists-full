from enum import StrEnum


class UploadMarketplaceListingAmazonReportResponse200Variant(StrEnum):
    DE = "de"
    EN = "en"
    ES = "es"
    FR = "fr"
    IT = "it"
    JA = "ja"

    def __str__(self) -> str:
        return str(self.value)
