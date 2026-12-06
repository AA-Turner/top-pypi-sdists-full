from enum import StrEnum


class SiteTwoStepErrorCode(StrEnum):
    FAILED = "failed"
    NOT_SUPPORTED = "not_supported"
    NO_ANSWER = "no_answer"
    READONLY = "readonly"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
