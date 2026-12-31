from enum import StrEnum


class LaunchZinnHubHandoverReasonCode(StrEnum):
    ADULT = "adult"
    ALREADY_LISTED = "already_listed"
    NO_DNS = "no_dns"
    SPAM = "spam"

    def __str__(self) -> str:
        return str(self.value)
