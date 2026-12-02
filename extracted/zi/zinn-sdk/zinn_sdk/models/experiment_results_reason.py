from enum import StrEnum


class ExperimentResultsReason(StrEnum):
    MALFORMED = "malformed"
    NOT_FOUND = "not_found"
    REFUSED = "refused"
    UNCONFIGURED = "unconfigured"
    UNREACHABLE = "unreachable"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
