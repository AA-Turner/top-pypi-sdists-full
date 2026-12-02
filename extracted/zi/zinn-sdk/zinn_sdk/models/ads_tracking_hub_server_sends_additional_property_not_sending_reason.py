from enum import StrEnum


class AdsTrackingHubServerSendsAdditionalPropertyNotSendingReason(StrEnum):
    NOACCOUNTID = "noAccountId"
    NOCONVERSIONID = "noConversionId"
    NOKEY = "noKey"
    NOTAGID = "noTagId"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
