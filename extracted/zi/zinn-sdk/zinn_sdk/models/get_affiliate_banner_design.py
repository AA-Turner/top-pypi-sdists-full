from enum import StrEnum


class GetAffiliateBannerDesign(StrEnum):
    DARK = "dark"
    LIGHT = "light"
    SCENE = "scene"
    VIKING = "viking"

    def __str__(self) -> str:
        return str(self.value)
