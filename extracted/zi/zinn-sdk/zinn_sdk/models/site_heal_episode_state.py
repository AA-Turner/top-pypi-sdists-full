from enum import StrEnum


class SiteHealEpisodeState(StrEnum):
    CLEARED = "cleared"
    CONFIRMING = "confirming"
    CUSTOMER_SIDE = "customer_side"
    ESCALATED = "escalated"
    HEALED = "healed"
    HEALING = "healing"

    def __str__(self) -> str:
        return str(self.value)
