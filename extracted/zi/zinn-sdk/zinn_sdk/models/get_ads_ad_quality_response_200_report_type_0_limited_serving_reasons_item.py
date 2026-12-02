from enum import StrEnum


class GetAdsAdQualityResponse200ReportType0LimitedServingReasonsItem(StrEnum):
    GENERICCOPY = "genericCopy"
    NEWADVERTISER = "newAdvertiser"
    OTHERBRANDS = "otherBrands"
    UNCLEARBRAND = "unclearBrand"

    def __str__(self) -> str:
        return str(self.value)
