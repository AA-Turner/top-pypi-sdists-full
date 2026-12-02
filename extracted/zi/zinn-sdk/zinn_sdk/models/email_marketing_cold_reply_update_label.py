from enum import StrEnum


class EmailMarketingColdReplyUpdateLabel(StrEnum):
    INTERESTED = "interested"
    LATER = "later"
    MEETING = "meeting"
    NOT_INTERESTED = "not_interested"
    VALUE_0 = ""
    WRONG_PERSON = "wrong_person"

    def __str__(self) -> str:
        return str(self.value)
