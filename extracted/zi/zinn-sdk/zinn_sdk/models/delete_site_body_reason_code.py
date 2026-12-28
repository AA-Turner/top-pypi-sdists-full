from enum import StrEnum


class DeleteSiteBodyReasonCode(StrEnum):
    DOMAIN_NOT_WORKING = "domain_not_working"
    MOVING_AWAY = "moving_away"
    NO_LONGER_NEEDED = "no_longer_needed"
    TEST_OR_MISTAKE = "test_or_mistake"
    TOO_HARD = "too_hard"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
