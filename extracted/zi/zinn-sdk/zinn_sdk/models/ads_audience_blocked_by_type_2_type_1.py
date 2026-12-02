from enum import StrEnum


class AdsAudienceBlockedByType2Type1(StrEnum):
    DEFERRED = "deferred"
    DISCONNECTED = "disconnected"
    KILLED = "killed"
    NEEDSRECONNECT = "needsReconnect"
    NOCONSENT = "noConsent"
    NODATAMANAGER = "noDataManager"
    NOSOURCECONSENT = "noSourceConsent"
    NOTERMS = "noTerms"
    NOTGOOGLE = "notGoogle"
    NOTINGOODSTANDING = "notInGoodStanding"
    PAUSED = "paused"

    def __str__(self) -> str:
        return str(self.value)
