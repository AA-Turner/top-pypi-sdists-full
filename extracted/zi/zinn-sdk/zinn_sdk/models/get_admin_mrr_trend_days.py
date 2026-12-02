from enum import IntEnum


class GetAdminMrrTrendDays(IntEnum):
    VALUE_30 = 30
    VALUE_90 = 90

    def __str__(self) -> str:
        return str(self.value)
