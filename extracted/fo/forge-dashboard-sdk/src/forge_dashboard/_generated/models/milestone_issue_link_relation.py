from enum import StrEnum

class MilestoneIssueLinkRelation(StrEnum):
    CLOSES = "closes"
    MENTIONS = "mentions"
    REFERENCES = "references"

    def __str__(self) -> str:
        return str(self.value)
