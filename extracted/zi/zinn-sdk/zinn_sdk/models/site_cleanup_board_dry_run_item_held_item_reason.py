from enum import StrEnum


class SiteCleanupBoardDryRunItemHeldItemReason(StrEnum):
    MALWARE_SUSPENSION = "malware_suspension"
    ONLINE_AFTER_TRIAL_END = "online_after_trial_end"
    OPEN_ABUSE_REPORT = "open_abuse_report"
    QUARANTINED = "quarantined"
    RESTRICTED = "restricted"
    STAFF_ACTION_AFTER_TRIAL_END = "staff_action_after_trial_end"

    def __str__(self) -> str:
        return str(self.value)
