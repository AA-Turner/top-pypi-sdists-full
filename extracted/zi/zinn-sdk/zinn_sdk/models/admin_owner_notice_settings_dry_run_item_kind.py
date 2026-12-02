from enum import StrEnum


class AdminOwnerNoticeSettingsDryRunItemKind(StrEnum):
    ACTIVATED = "activated"
    BUSINESS_LIVE = "business_live"
    CHATGPT_ADS_PAYMENT = "chatgpt_ads_payment"
    CHATGPT_ADS_SIGNUP = "chatgpt_ads_signup"
    CHATGPT_ADS_TRIAL = "chatgpt_ads_trial"
    ENDED_UNCONVERTED = "ended_unconverted"
    FREE_PLAN_SIGNUP = "free_plan_signup"
    FREE_PLAN_UPGRADE = "free_plan_upgrade"
    LATE_CONVERSION = "late_conversion"

    def __str__(self) -> str:
        return str(self.value)
