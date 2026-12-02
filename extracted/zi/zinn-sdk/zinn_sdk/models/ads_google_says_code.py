from enum import StrEnum


class AdsGoogleSaysCode(StrEnum):
    GOOGLEKEYWORDSINDESCRIPTIONS = "googleKeywordsInDescriptions"
    GOOGLEKEYWORDSINHEADLINES = "googleKeywordsInHeadlines"
    GOOGLEMOREDESCRIPTIONS = "googleMoreDescriptions"
    GOOGLEMOREHEADLINES = "googleMoreHeadlines"
    GOOGLEOTHER = "googleOther"
    GOOGLESITELINKS = "googleSitelinks"
    GOOGLEUNIQUEORUNPIN = "googleUniqueOrUnpin"

    def __str__(self) -> str:
        return str(self.value)
