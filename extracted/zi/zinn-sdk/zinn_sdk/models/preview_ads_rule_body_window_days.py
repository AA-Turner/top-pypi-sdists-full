from enum import IntEnum


class PreviewAdsRuleBodyWindowDays(IntEnum):
    VALUE_1 = 1
    VALUE_3 = 3
    VALUE_7 = 7
    VALUE_14 = 14
    VALUE_30 = 30

    def __str__(self) -> str:
        return str(self.value)
