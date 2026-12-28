from enum import StrEnum


class EmailMarketingSegmentRuleField(StrEnum):
    ADDED = "added"
    ATTRIBUTE = "attribute"
    CLICKED = "clicked"
    CONSENT = "consent"
    LANGUAGE = "language"
    LIST = "list"
    OPENED = "opened"
    STATUS = "status"
    TAG = "tag"

    def __str__(self) -> str:
        return str(self.value)
