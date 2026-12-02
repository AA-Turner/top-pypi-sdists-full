from enum import StrEnum


class GetAdsAdQualityResponse200ReportType0LimitedServingFixesItemCode(StrEnum):
    ADDBRANDTOCOPY = "addBrandToCopy"
    PINDOMAIN = "pinDomain"
    REMOVEOTHERBRANDS = "removeOtherBrands"
    SPECIFICLINES = "specificLines"

    def __str__(self) -> str:
        return str(self.value)
