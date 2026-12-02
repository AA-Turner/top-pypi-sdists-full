from enum import StrEnum


class AdsTrackingCheckDiagnosesItemCode(StrEnum):
    CHECKOUTROUNDTRIP = "checkoutRoundTrip"
    DOUBLECOUNTING = "doubleCounting"
    LOSTCLICKIDS = "lostClickIds"
    MISSINGTAG = "missingTag"
    NOSOURCE = "noSource"
    NOUPLOADACTION = "noUploadAction"
    OFFSITEOUTCOME = "offSiteOutcome"
    PROVIDERGAP = "providerGap"
    UNDERCOUNT = "undercount"
    UNREADABLE = "unreadable"
    UPLOADACTIONNOTPRIMARY = "uploadActionNotPrimary"
    UPLOADREQUESTREJECTED = "uploadRequestRejected"
    UPLOADRESPONSEUNREADABLE = "uploadResponseUnreadable"

    def __str__(self) -> str:
        return str(self.value)
