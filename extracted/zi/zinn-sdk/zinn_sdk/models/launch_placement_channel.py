from enum import StrEnum


class LaunchPlacementChannel(StrEnum):
    LAUNCH_SITE = "launch_site"
    ZINN_HUB = "zinn_hub"

    def __str__(self) -> str:
        return str(self.value)
