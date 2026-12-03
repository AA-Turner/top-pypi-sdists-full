from enum import StrEnum


class AiSiteAgentPreferenceReasonCode(StrEnum):
    MANUAL_UNDO = "manual_undo"
    NOT_PROVEN_YET = "not_proven_yet"
    ONE_SITE_FIRST = "one_site_first"
    REHEARSED_ROLLBACK = "rehearsed_rollback"
    SELF_HEALING = "self_healing"
    SINGLE_SITE_CHECKED = "single_site_checked"
    UNKNOWN_ACTION = "unknown_action"

    def __str__(self) -> str:
        return str(self.value)
