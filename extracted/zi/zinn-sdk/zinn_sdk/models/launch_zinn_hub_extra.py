from enum import StrEnum


class LaunchZinnHubExtra(StrEnum):
    FEATURED = "featured"
    SPOTLIGHT_7 = "spotlight_7"

    def __str__(self) -> str:
        return str(self.value)
