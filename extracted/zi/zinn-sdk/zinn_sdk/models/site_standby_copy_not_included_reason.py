from enum import StrEnum


class SiteStandbyCopyNotIncludedReason(StrEnum):
    NOT_ELIGIBLE = "not_eligible"
    NOT_IN_GOOD_STANDING = "not_in_good_standing"
    NO_ACTIVE_PLAN = "no_active_plan"
    NO_OWN_DOMAIN = "no_own_domain"
    PLAN_BELOW_SCALE = "plan_below_scale"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
