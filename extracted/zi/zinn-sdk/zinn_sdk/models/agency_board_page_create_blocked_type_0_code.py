from enum import StrEnum


class AgencyBoardPageCreateBlockedType0Code(StrEnum):
    BOARDS_NOT_IN_PLAN = "boards_not_in_plan"
    NO_ACTIVE_PLAN = "no_active_plan"

    def __str__(self) -> str:
        return str(self.value)
