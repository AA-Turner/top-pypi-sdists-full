from enum import StrEnum


class PartnerSiteResourcesLimitsReason(StrEnum):
    APP_SIZE = "app_size"
    APP_SIZE_BELOW_RUNG = "app_size_below_rung"
    BOX_FLOOR = "box_floor"
    PLAN = "plan"

    def __str__(self) -> str:
        return str(self.value)
