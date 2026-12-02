from enum import StrEnum


class UpdateAdminLifecycleSequenceKey(StrEnum):
    CROSS_SELL = "cross_sell"
    FREE_ONBOARDING = "free_onboarding"
    TRIAL_ACTIVE = "trial_active"
    TRIAL_CROSSSELL = "trial_crosssell"
    TRIAL_ENDING = "trial_ending"
    TRIAL_NOSIGNIN = "trial_nosignin"
    TRIAL_NOSITE = "trial_nosite"
    TRIAL_NURTURE = "trial_nurture"
    TRIAL_WINBACK = "trial_winback"

    def __str__(self) -> str:
        return str(self.value)
