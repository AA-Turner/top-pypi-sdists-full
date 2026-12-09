from enum import StrEnum


class AgencyRecurringRunOutcome(StrEnum):
    FAILED = "failed"
    FINISHED = "finished"
    ISSUED = "issued"
    SKIPPED = "skipped"
    SKIPPED_NOT_IN_GOOD_STANDING = "skipped_not_in_good_standing"

    def __str__(self) -> str:
        return str(self.value)
