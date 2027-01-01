from enum import StrEnum

class RateLimitBudgetName(StrEnum):
    GRAPHQL = "graphql"
    REST = "rest"

    def __str__(self) -> str:
        return str(self.value)
