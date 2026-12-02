from enum import StrEnum


class HumanQueueEntryReviewReason(StrEnum):
    INFORMAL_REGISTER = "informal_register"
    NO_ADJUDICATOR = "no_adjudicator"
    OFF_TOPIC = "off_topic"
    REPEATED_REJECTION = "repeated_rejection"
    REPORTED_WRONG = "reported_wrong"
    SOURCE_CHANGED = "source_changed"
    VENDOR_REFUSED = "vendor_refused"
    WORD_UNVERIFIED = "word_unverified"

    def __str__(self) -> str:
        return str(self.value)
