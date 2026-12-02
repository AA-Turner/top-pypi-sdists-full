from enum import StrEnum


class EmailMarketingDeliverabilitySettingsOverriddenItem(StrEnum):
    BOUNCE_PAUSE_BPS = "bounce_pause_bps"
    BOUNCE_PAUSE_ENABLED = "bounce_pause_enabled"
    COMPLAINT_PAUSE_BPS = "complaint_pause_bps"
    COMPLAINT_PAUSE_ENABLED = "complaint_pause_enabled"

    def __str__(self) -> str:
        return str(self.value)
