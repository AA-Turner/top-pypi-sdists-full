from enum import StrEnum


class SeoAnalyticsReportRequestDimensionsItem(StrEnum):
    COUNTRY = "country"
    DATE = "date"
    DEVICECATEGORY = "deviceCategory"
    LANDINGPAGE = "landingPage"
    LANDINGPAGEPLUSQUERYSTRING = "landingPagePlusQueryString"
    PAGEPATH = "pagePath"
    SESSIONDEFAULTCHANNELGROUP = "sessionDefaultChannelGroup"
    SESSIONMEDIUM = "sessionMedium"
    SESSIONSOURCE = "sessionSource"

    def __str__(self) -> str:
        return str(self.value)
