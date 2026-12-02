from enum import StrEnum


class GetAdminAcquisitionAdSourcesIncludeTests(StrEnum):
    TRUE = "true"
    VALUE_0 = "1"
    VALUE_2 = ""

    def __str__(self) -> str:
        return str(self.value)
