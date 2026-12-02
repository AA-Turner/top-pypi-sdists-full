from enum import StrEnum


class ConnectionProviderDescriptorAllowListReason(StrEnum):
    NOT_APPLICABLE = "not_applicable"
    NOT_MEASURED = "not_measured"
    NOT_PINNED = "not_pinned"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
