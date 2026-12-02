from enum import StrEnum


class RivalCapabilityRuling(StrEnum):
    BUILT = "built"
    HAVE_IT = "have_it"
    NOT_APPLICABLE = "not_applicable"
    PLANNED = "planned"

    def __str__(self) -> str:
        return str(self.value)
