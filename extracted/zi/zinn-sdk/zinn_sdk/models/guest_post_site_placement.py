from enum import StrEnum


class GuestPostSitePlacement(StrEnum):
    GUEST_POST = "guest_post"
    PRESS_RELEASE_SYNDICATION = "press_release_syndication"

    def __str__(self) -> str:
        return str(self.value)
