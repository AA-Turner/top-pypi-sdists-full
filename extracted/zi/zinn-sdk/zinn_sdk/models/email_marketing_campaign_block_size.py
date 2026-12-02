from enum import IntEnum


class EmailMarketingCampaignBlockSize(IntEnum):
    VALUE_8 = 8
    VALUE_16 = 16
    VALUE_24 = 24
    VALUE_32 = 32
    VALUE_48 = 48
    VALUE_64 = 64

    def __str__(self) -> str:
        return str(self.value)
