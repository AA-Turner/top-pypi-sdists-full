from enum import StrEnum


class AdminPanelCardPlacement(StrEnum):
    ADMIN_BAR = "admin_bar"
    CARDS = "cards"
    PLAN_LINK = "plan_link"

    def __str__(self) -> str:
        return str(self.value)
