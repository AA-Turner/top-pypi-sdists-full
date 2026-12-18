from enum import IntEnum


class SocialVariantCreateDeleteAfterHours(IntEnum):
    VALUE_0 = 0
    VALUE_24 = 24
    VALUE_168 = 168
    VALUE_720 = 720
    VALUE_2160 = 2160

    def __str__(self) -> str:
        return str(self.value)
