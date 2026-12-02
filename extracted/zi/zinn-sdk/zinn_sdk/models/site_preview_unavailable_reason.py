from enum import StrEnum


class SitePreviewUnavailableReason(StrEnum):
    NONE_ISSUED = "none_issued"
    NOT_NEEDED = "not_needed"
    UNSUPPORTED_DRIVER = "unsupported_driver"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
