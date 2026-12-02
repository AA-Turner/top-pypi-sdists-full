from enum import StrEnum


class AdsCrmStageRuleStep(StrEnum):
    LEAD = "lead"
    OPPORTUNITY = "opportunity"
    QUALIFIED = "qualified"
    WON = "won"

    def __str__(self) -> str:
        return str(self.value)
