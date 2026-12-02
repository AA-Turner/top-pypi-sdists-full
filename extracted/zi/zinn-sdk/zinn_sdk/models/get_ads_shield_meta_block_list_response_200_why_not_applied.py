from enum import StrEnum


class GetAdsShieldMetaBlockListResponse200WhyNotApplied(StrEnum):
    METAAPINOTGRANTED = "metaApiNotGranted"

    def __str__(self) -> str:
        return str(self.value)
