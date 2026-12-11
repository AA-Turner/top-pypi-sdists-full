from enum import StrEnum


class SkipSeoAutopilotHumanTaskBodyReason(StrEnum):
    ALREADY_LISTED = "already_listed"
    NOT_RELEVANT = "not_relevant"
    NO_PHONE = "no_phone"
    OTHER = "other"

    def __str__(self) -> str:
        return str(self.value)
