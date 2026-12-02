from enum import StrEnum


class SeoAnalyticsReportRequestMetricsItem(StrEnum):
    AVERAGESESSIONDURATION = "averageSessionDuration"
    BOUNCERATE = "bounceRate"
    CONVERSIONS = "conversions"
    ECOMMERCEPURCHASES = "ecommercePurchases"
    ENGAGEDSESSIONS = "engagedSessions"
    ENGAGEMENTRATE = "engagementRate"
    KEYEVENTS = "keyEvents"
    NEWUSERS = "newUsers"
    PUBLISHERADCLICKS = "publisherAdClicks"
    PUBLISHERADIMPRESSIONS = "publisherAdImpressions"
    PURCHASEREVENUE = "purchaseRevenue"
    SCREENPAGEVIEWS = "screenPageViews"
    SESSIONS = "sessions"
    TOTALADREVENUE = "totalAdRevenue"
    TOTALREVENUE = "totalRevenue"
    TOTALUSERS = "totalUsers"

    def __str__(self) -> str:
        return str(self.value)
