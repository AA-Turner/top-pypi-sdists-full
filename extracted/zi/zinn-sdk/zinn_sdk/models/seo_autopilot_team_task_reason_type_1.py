from enum import StrEnum


class SeoAutopilotTeamTaskReasonType1(StrEnum):
    ASSISTED = "assisted"
    HAND_ONLY = "hand_only"
    PERSON_CHECK = "person_check"
    SOCIAL_SIGN_IN = "social_sign_in"

    def __str__(self) -> str:
        return str(self.value)
