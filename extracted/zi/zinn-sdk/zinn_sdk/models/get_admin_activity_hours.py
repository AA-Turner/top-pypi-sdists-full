from enum import StrEnum


class GetAdminActivityHours(StrEnum):
    VALUE_0 = "1"
    VALUE_1 = "24"
    VALUE_2 = "168"

    def __str__(self) -> str:
        return str(self.value)
