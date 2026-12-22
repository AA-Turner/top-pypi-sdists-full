from enum import StrEnum


class ContainerCheckFindingType(StrEnum):
    ADVISORY = "advisory"
    LOOKALIKE = "lookalike"
    NOT_PUBLISHED = "not_published"
    OUTDATED = "outdated"

    def __str__(self) -> str:
        return str(self.value)
