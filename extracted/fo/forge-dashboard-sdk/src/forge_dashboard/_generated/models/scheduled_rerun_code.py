from enum import StrEnum

class ScheduledRerunCode(StrEnum):
    FORGE_UNREACHABLE = "forge_unreachable"
    RATE_LIMITED = "rate_limited"
    RERUN_UNSUPPORTED = "rerun_unsupported"
    RUN_TOO_OLD = "run_too_old"
    WORKFLOW_DISABLED = "workflow_disabled"

    def __str__(self) -> str:
        return str(self.value)
