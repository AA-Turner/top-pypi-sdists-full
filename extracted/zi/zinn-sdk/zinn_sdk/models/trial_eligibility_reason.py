from enum import StrEnum


class TrialEligibilityReason(StrEnum):
    ALREADY_SUBSCRIBED = "already_subscribed"
    ALREADY_USED = "already_used"
    AWAITING_PROVIDER_PLAN = "awaiting_provider_plan"
    NO_BILLING_ORG = "no_billing_org"
    NO_TRIAL_ON_PLAN = "no_trial_on_plan"
    USED_BY_YOU_OR_COMPANY = "used_by_you_or_company"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
