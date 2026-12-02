from enum import StrEnum


class AgencyBoardAiRunSkipKind(StrEnum):
    NOTHING_TO_DO = "nothing_to_do"
    NOT_ENTITLED = "not_entitled"
    NOT_IN_GOOD_STANDING = "not_in_good_standing"
    UNAVAILABLE = "unavailable"

    def __str__(self) -> str:
        return str(self.value)
