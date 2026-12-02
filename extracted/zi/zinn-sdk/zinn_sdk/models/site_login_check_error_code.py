from enum import StrEnum


class SiteLoginCheckErrorCode(StrEnum):
    FAILED = "failed"
    NOT_SUPPORTED = "not_supported"
    NO_WIDGET = "no_widget"
    OWN_KEYS_MISSING = "own_keys_missing"
    READONLY = "readonly"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
