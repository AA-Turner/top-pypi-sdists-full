from enum import StrEnum


class SeoAutopilotListingGroup(StrEnum):
    DONE = "done"
    NEEDS_YOU = "needs_you"
    NOT_FOR_YOU = "not_for_you"
    ON_IT = "on_it"

    def __str__(self) -> str:
        return str(self.value)
