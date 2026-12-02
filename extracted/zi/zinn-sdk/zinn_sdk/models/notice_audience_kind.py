from enum import StrEnum


class NoticeAudienceKind(StrEnum):
    EVERYONE = "everyone"
    ORGS = "orgs"

    def __str__(self) -> str:
        return str(self.value)
