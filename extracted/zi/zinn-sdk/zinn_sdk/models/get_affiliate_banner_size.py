from enum import StrEnum


class GetAffiliateBannerSize(StrEnum):
    VALUE_0 = "300x250"
    VALUE_1 = "728x90"
    VALUE_10 = "1080x1920"
    VALUE_2 = "160x600"
    VALUE_3 = "300x600"
    VALUE_4 = "320x50"
    VALUE_5 = "970x250"
    VALUE_6 = "336x280"
    VALUE_7 = "468x60"
    VALUE_8 = "1200x628"
    VALUE_9 = "1080x1080"

    def __str__(self) -> str:
        return str(self.value)
