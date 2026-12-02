from enum import StrEnum


class ProviderAccountAssignmentSubjectKind(StrEnum):
    SITE = "site"
    ZONE = "zone"

    def __str__(self) -> str:
        return str(self.value)
