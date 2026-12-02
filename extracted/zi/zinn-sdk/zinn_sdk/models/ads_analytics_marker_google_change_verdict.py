from enum import StrEnum


class AdsAnalyticsMarkerGoogleChangeVerdict(StrEnum):
    BREAKS_RULE = "breaks_rule"
    NEEDS_APPROVAL = "needs_approval"
    RISKY = "risky"
    WITHIN_RULES = "within_rules"

    def __str__(self) -> str:
        return str(self.value)
