from enum import IntEnum


class SetSiteOffsiteBodyRetentionDays(IntEnum):
    VALUE_7 = 7
    VALUE_30 = 30
    VALUE_90 = 90
    VALUE_180 = 180
    VALUE_365 = 365

    def __str__(self) -> str:
        return str(self.value)
