from enum import StrEnum


class AdsWebhookEventName(StrEnum):
    ADS_ALERT_STARTED = "ads.alert.started"
    ADS_CHANGE_APPLIED = "ads.change.applied"
    ADS_FINDING_OPENED = "ads.finding.opened"

    def __str__(self) -> str:
        return str(self.value)
