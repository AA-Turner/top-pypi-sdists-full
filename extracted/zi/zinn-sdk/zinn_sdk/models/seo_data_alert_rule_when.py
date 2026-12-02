from enum import StrEnum


class SeoDataAlertRuleWhen(StrEnum):
    ABOVE = "above"
    BELOW = "below"
    DROPS = "drops"
    RISES = "rises"

    def __str__(self) -> str:
        return str(self.value)
