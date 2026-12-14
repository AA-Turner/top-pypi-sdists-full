from enum import StrEnum


class TrialStartRefundTermsDoor(StrEnum):
    APP_TRIAL = "app_trial"
    PUBLIC_TRIAL_SOCIAL = "public_trial_social"

    def __str__(self) -> str:
        return str(self.value)
